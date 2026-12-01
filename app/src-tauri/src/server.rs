//! The server process: start it, stop it, and stop one a crashed shell left behind.
//!
//! Its stdin stays open for as long as the shell lives. The server runs with
//! `--exit-on-stdin-eof`, so closing the pipe (a quit, or the shell dying by `kill -9`)
//! shuts it down gracefully. `server.pid` in the data folder lets the next launch stop a
//! server that outlived that.

use std::ffi::OsString;
use std::fs::{self, OpenOptions};
use std::io;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::thread;
use std::time::{Duration, Instant};

use crate::payload::Payload;

pub const STOP_GRACE: Duration = Duration::from_secs(10);
const POLL_INTERVAL: Duration = Duration::from_millis(100);
const PID_FILE: &str = "server.pid";
const STDERR_FILE: &str = "server-stderr.log";
/// Only a process whose command line has this in it is ever stopped as a leftover.
const ENTRY_NAME: &str = "desktop_entry.py";

/// The folders the shell gives the server.
pub struct Folders {
    pub data_dir: PathBuf,
    pub log_dir: PathBuf,
}

#[derive(Debug, PartialEq, Eq)]
pub enum StopOutcome {
    /// The server exited by itself after its stdin closed.
    Exited,
    /// It was still running after the grace period and was killed.
    Killed,
}

/// The command line after the interpreter: `-I -B entry --data-dir ...`.
pub fn server_args(payload: &Payload, folders: &Folders) -> Vec<OsString> {
    let mut args: Vec<OsString> = vec!["-I".into(), "-B".into(), payload.entry.clone().into()];
    args.extend(["--data-dir".into(), folders.data_dir.clone().into()]);
    args.extend(["--log-dir".into(), folders.log_dir.clone().into()]);
    args.extend(["--ui-dir".into(), payload.ui_dir.clone().into()]);
    if let Some(model_dir) = &payload.model_dir {
        args.extend(["--model-dir".into(), model_dir.clone().into()]);
    }
    args.push("--exit-on-stdin-eof".into());
    args
}

/// Start the server with stdin and stdout piped and stderr appended to the log folder.
/// Its pid goes to `server.pid` for the next launch.
pub fn spawn(payload: &Payload, folders: &Folders) -> io::Result<Child> {
    fs::create_dir_all(&folders.log_dir)?;
    let stderr = OpenOptions::new()
        .create(true)
        .append(true)
        .open(folders.log_dir.join(STDERR_FILE))?;
    let child = Command::new(&payload.python)
        .args(server_args(payload, folders))
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::from(stderr))
        .spawn()?;
    fs::write(pid_file(&folders.data_dir), child.id().to_string())?;
    Ok(child)
}

/// Close the server's stdin so it shuts down cleanly; kill it after `grace`.
pub fn stop(child: &mut Child, data_dir: &Path, grace: Duration) -> StopOutcome {
    drop(child.stdin.take());
    let deadline = Instant::now() + grace;
    let outcome = loop {
        if let Ok(Some(_)) = child.try_wait() {
            break StopOutcome::Exited;
        }
        if Instant::now() >= deadline {
            let _ = child.kill();
            let _ = child.wait();
            break StopOutcome::Killed;
        }
        thread::sleep(POLL_INTERVAL);
    };
    let _ = fs::remove_file(pid_file(data_dir));
    outcome
}

pub fn pid_file(data_dir: &Path) -> PathBuf {
    data_dir.join(PID_FILE)
}

/// Stop the server a previous run left behind, if `server.pid` names one that is still ours.
/// Returns true when a process was stopped. A pid that now belongs to another program is left alone.
pub fn stop_leftover(data_dir: &Path, grace: Duration) -> bool {
    let path = pid_file(data_dir);
    let pid = fs::read_to_string(&path)
        .ok()
        .and_then(|text| text.trim().parse::<u32>().ok());
    let _ = fs::remove_file(&path);
    let Some(pid) = pid else {
        return false;
    };
    if !command_line(pid).is_some_and(|line| line.contains(ENTRY_NAME)) {
        return false;
    }
    signal(pid, "TERM");
    let deadline = Instant::now() + grace;
    while is_alive(pid) {
        if Instant::now() >= deadline {
            signal(pid, "KILL");
            break;
        }
        thread::sleep(POLL_INTERVAL);
    }
    true
}

/// The command line of process `pid`, or None when there is no such process.
fn command_line(pid: u32) -> Option<String> {
    let output = Command::new("ps")
        .args(["-p", &pid.to_string(), "-o", "command="])
        .output()
        .ok()?;
    let line = String::from_utf8_lossy(&output.stdout).trim().to_string();
    (output.status.success() && !line.is_empty()).then_some(line)
}

fn is_alive(pid: u32) -> bool {
    // A zombie still answers `kill -0`; ps reports its state as Z.
    Command::new("ps")
        .args(["-p", &pid.to_string(), "-o", "stat="])
        .output()
        .is_ok_and(|output| {
            let state = String::from_utf8_lossy(&output.stdout);
            output.status.success() && !state.trim().is_empty() && !state.trim().starts_with('Z')
        })
}

fn signal(pid: u32, name: &str) {
    let _ = Command::new("kill")
        .args([&format!("-{name}"), &pid.to_string()])
        .status();
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::payload::PayloadSource;
    use crate::ready::read_ready_port;
    use std::io::{BufRead, BufReader};
    use std::os::unix::fs::PermissionsExt;

    fn script(dir: &Path, name: &str, body: &str) -> PathBuf {
        let path = dir.join(name);
        fs::write(&path, format!("#!/bin/sh\n{body}\n")).unwrap();
        fs::set_permissions(&path, fs::Permissions::from_mode(0o755)).unwrap();
        path
    }

    fn payload(python: PathBuf, model_dir: Option<PathBuf>) -> Payload {
        Payload {
            python,
            entry: PathBuf::from("/app/server/desktop_entry.py"),
            ui_dir: PathBuf::from("/app/ui"),
            model_dir,
            source: PayloadSource::Bundle,
        }
    }

    fn folders(root: &Path) -> Folders {
        Folders {
            data_dir: root.join("data"),
            log_dir: root.join("logs"),
        }
    }

    fn as_text(args: Vec<OsString>) -> Vec<String> {
        args.into_iter()
            .map(|arg| arg.to_string_lossy().into_owned())
            .collect()
    }

    #[test]
    fn arguments_follow_the_entry_point_contract() {
        let root = Path::new("/home/u");
        let args = as_text(server_args(&payload("python".into(), None), &folders(root)));
        assert_eq!(
            args,
            [
                "-I",
                "-B",
                "/app/server/desktop_entry.py",
                "--data-dir",
                "/home/u/data",
                "--log-dir",
                "/home/u/logs",
                "--ui-dir",
                "/app/ui",
                "--exit-on-stdin-eof",
            ]
        );
    }

    #[test]
    fn arguments_include_the_model_when_there_is_one() {
        let model = Some(PathBuf::from("/app/model"));
        let args = as_text(server_args(
            &payload("python".into(), model),
            &folders(Path::new("/h")),
        ));
        let at = args.iter().position(|arg| arg == "--model-dir").unwrap();
        assert_eq!(args[at + 1], "/app/model");
    }

    #[test]
    fn start_ready_line_and_graceful_stop() {
        let root = tempfile::tempdir().unwrap();
        fs::create_dir_all(root.path().join("data")).unwrap();
        // ready at once; leaves when stdin closes
        let python = script(
            root.path(),
            "python",
            "echo 'CS_READY {\"port\": 4242}'\ncat > /dev/null",
        );
        let folders = folders(root.path());
        let mut child = spawn(&payload(python, None), &folders).unwrap();

        let mut lines = BufReader::new(child.stdout.take().unwrap()).lines();
        assert_eq!(read_ready_port(&mut lines), Some(4242));
        assert_eq!(
            fs::read_to_string(pid_file(&folders.data_dir)).unwrap(),
            child.id().to_string()
        );

        assert_eq!(
            stop(&mut child, &folders.data_dir, Duration::from_secs(5)),
            StopOutcome::Exited
        );
        assert!(!pid_file(&folders.data_dir).exists());
    }

    #[test]
    fn a_server_that_ignores_stdin_is_killed_after_the_grace_period() {
        let root = tempfile::tempdir().unwrap();
        fs::create_dir_all(root.path().join("data")).unwrap();
        let python = script(root.path(), "python", "sleep 60");
        let folders = folders(root.path());
        let mut child = spawn(&payload(python, None), &folders).unwrap();

        let started = Instant::now();
        assert_eq!(
            stop(&mut child, &folders.data_dir, Duration::from_millis(500)),
            StopOutcome::Killed
        );
        assert!(started.elapsed() < Duration::from_secs(10));
        assert!(child.try_wait().unwrap().is_some());
    }

    #[test]
    fn the_server_log_gets_stderr() {
        let root = tempfile::tempdir().unwrap();
        fs::create_dir_all(root.path().join("data")).unwrap();
        let python = script(root.path(), "python", "echo oops >&2");
        let folders = folders(root.path());
        let mut child = spawn(&payload(python, None), &folders).unwrap();
        child.wait().unwrap();
        let log = fs::read_to_string(folders.log_dir.join(STDERR_FILE)).unwrap();
        assert_eq!(log.trim(), "oops");
    }

    #[test]
    fn a_leftover_server_is_stopped() {
        let root = tempfile::tempdir().unwrap();
        // a stand-in whose command line names the entry point, like the real server's
        let entry = script(root.path(), ENTRY_NAME, "sleep 60");
        let mut leftover = Command::new(&entry).spawn().unwrap();
        fs::write(pid_file(root.path()), leftover.id().to_string()).unwrap();

        assert!(stop_leftover(root.path(), Duration::from_secs(5)));
        assert!(leftover.wait().is_ok());
        assert!(!pid_file(root.path()).exists());
    }

    #[test]
    fn a_pid_that_is_not_ours_is_left_alone() {
        let root = tempfile::tempdir().unwrap();
        let mut bystander = Command::new("sleep").arg("60").spawn().unwrap();
        fs::write(pid_file(root.path()), bystander.id().to_string()).unwrap();

        assert!(!stop_leftover(root.path(), Duration::from_millis(200)));
        assert!(
            bystander.try_wait().unwrap().is_none(),
            "the other program must still run"
        );
        assert!(!pid_file(root.path()).exists());
        bystander.kill().unwrap();
        bystander.wait().unwrap();
    }

    #[test]
    fn no_pid_file_or_a_dead_pid_is_nothing_to_stop() {
        let root = tempfile::tempdir().unwrap();
        assert!(!stop_leftover(root.path(), Duration::from_millis(100)));

        let mut finished = Command::new("true").spawn().unwrap();
        finished.wait().unwrap();
        fs::write(pid_file(root.path()), finished.id().to_string()).unwrap();
        assert!(!stop_leftover(root.path(), Duration::from_millis(100)));
        fs::write(pid_file(root.path()), "not a pid").unwrap();
        assert!(!stop_leftover(root.path(), Duration::from_millis(100)));
    }
}
