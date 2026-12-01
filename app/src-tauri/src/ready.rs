//! The server's ready line: `CS_READY {"port": N}` on stdout once it is listening.

const READY_PREFIX: &str = "CS_READY ";

/// The port in a ready line, or None when the line is anything else.
pub fn parse_ready_line(line: &str) -> Option<u16> {
    let json = line.trim_end().strip_prefix(READY_PREFIX)?;
    let value: serde_json::Value = serde_json::from_str(json).ok()?;
    u16::try_from(value["port"].as_u64()?).ok()
}

/// Read lines until the ready line; None when stdout ends first (the server exited).
pub fn read_ready_port(lines: &mut impl Iterator<Item = std::io::Result<String>>) -> Option<u16> {
    lines
        .map_while(Result::ok)
        .find_map(|line| parse_ready_line(&line))
}

/// Keep reading the server's stdout until it closes, so the pipe never fills.
pub fn drain(lines: impl Iterator<Item = std::io::Result<String>>) {
    for _ in lines.map_while(Result::ok) {}
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{BufReader, Cursor};

    #[test]
    fn parses_the_port() {
        assert_eq!(parse_ready_line(r#"CS_READY {"port": 8765}"#), Some(8765));
        assert_eq!(
            parse_ready_line("CS_READY {\"port\":51234}\r\n"),
            Some(51234)
        );
    }

    #[test]
    fn rejects_other_lines() {
        assert_eq!(parse_ready_line("INFO started"), None);
        assert_eq!(parse_ready_line("CS_READY"), None);
        assert_eq!(parse_ready_line("CS_READY not json"), None);
        assert_eq!(parse_ready_line(r#"CS_READY {"host": "x"}"#), None);
        assert_eq!(parse_ready_line(r#"CS_READY {"port": 70000}"#), None);
        assert_eq!(parse_ready_line(r#"CS_READY {"port": "8765"}"#), None);
    }

    #[test]
    fn finds_the_ready_line_after_noise() {
        use std::io::BufRead;
        let text = "warming up\nCS_READY {\"port\": 9000}\nlater\n";
        let mut lines = BufReader::new(Cursor::new(text)).lines();
        assert_eq!(read_ready_port(&mut lines), Some(9000));
        // what follows stays readable for the drain
        assert_eq!(lines.next().unwrap().unwrap(), "later");
    }

    #[test]
    fn none_when_stdout_ends_without_it() {
        use std::io::BufRead;
        let mut lines = BufReader::new(Cursor::new("one\ntwo\n")).lines();
        assert_eq!(read_ready_port(&mut lines), None);
    }
}
