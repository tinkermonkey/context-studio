//! Is the server answering? A plain HTTP GET on the loopback port, no client library.

use std::io::{Read, Write};
use std::net::{Ipv4Addr, SocketAddr, TcpStream};
use std::thread;
use std::time::{Duration, Instant};

pub const HEALTH_PATH: &str = "/api/v1/admin/health";
pub const HEALTH_TIMEOUT: Duration = Duration::from_secs(120);
const POLL_INTERVAL: Duration = Duration::from_millis(100);
const CONNECT_TIMEOUT: Duration = Duration::from_secs(2);
const READ_TIMEOUT: Duration = Duration::from_secs(5);

#[derive(Debug, PartialEq, Eq)]
pub enum HealthFailure {
    TimedOut,
    ServerGone,
}

/// True when GET `path` on 127.0.0.1:`port` answers 200.
pub fn is_healthy(port: u16, path: &str) -> bool {
    let address = SocketAddr::from((Ipv4Addr::LOCALHOST, port));
    let Ok(mut stream) = TcpStream::connect_timeout(&address, CONNECT_TIMEOUT) else {
        return false;
    };
    let _ = stream.set_read_timeout(Some(READ_TIMEOUT));
    let request =
        format!("GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n");
    if stream.write_all(request.as_bytes()).is_err() {
        return false;
    }
    let mut response = String::new();
    let _ = stream.read_to_string(&mut response);
    response.starts_with("HTTP/1.1 200")
}

/// Poll until healthy, the timeout passes, or `server_gone` says the process has exited.
pub fn wait_until_healthy(
    port: u16,
    path: &str,
    timeout: Duration,
    server_gone: impl Fn() -> bool,
) -> Result<(), HealthFailure> {
    let deadline = Instant::now() + timeout;
    loop {
        if is_healthy(port, path) {
            return Ok(());
        }
        if server_gone() {
            return Err(HealthFailure::ServerGone);
        }
        if Instant::now() > deadline {
            return Err(HealthFailure::TimedOut);
        }
        thread::sleep(POLL_INTERVAL);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::net::TcpListener;

    /// Answer every request with `status_line` on a free port.
    fn serve(status_line: &'static str) -> u16 {
        let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
        let port = listener.local_addr().unwrap().port();
        thread::spawn(move || {
            for mut stream in listener.incoming().map_while(Result::ok) {
                let mut buffer = [0u8; 1024];
                let _ = stream.read(&mut buffer);
                let _ = stream
                    .write_all(format!("{status_line}\r\nContent-Length: 0\r\n\r\n").as_bytes());
            }
        });
        port
    }

    fn closed_port() -> u16 {
        TcpListener::bind((Ipv4Addr::LOCALHOST, 0))
            .unwrap()
            .local_addr()
            .unwrap()
            .port()
    }

    #[test]
    fn healthy_on_200() {
        assert!(is_healthy(serve("HTTP/1.1 200 OK"), HEALTH_PATH));
    }

    #[test]
    fn not_healthy_on_other_statuses_or_nothing_listening() {
        assert!(!is_healthy(
            serve("HTTP/1.1 503 Service Unavailable"),
            HEALTH_PATH
        ));
        assert!(!is_healthy(closed_port(), HEALTH_PATH));
    }

    #[test]
    fn wait_returns_when_healthy() {
        let port = serve("HTTP/1.1 200 OK");
        assert_eq!(
            wait_until_healthy(port, HEALTH_PATH, Duration::from_secs(5), || false),
            Ok(())
        );
    }

    #[test]
    fn wait_times_out() {
        let port = serve("HTTP/1.1 503 Service Unavailable");
        let result = wait_until_healthy(port, HEALTH_PATH, Duration::from_millis(300), || false);
        assert_eq!(result, Err(HealthFailure::TimedOut));
    }

    #[test]
    fn wait_stops_when_the_server_is_gone() {
        let result =
            wait_until_healthy(closed_port(), HEALTH_PATH, Duration::from_secs(60), || true);
        assert_eq!(result, Err(HealthFailure::ServerGone));
    }
}
