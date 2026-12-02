//! Which app this is: the release app or the dev app (any debug build).
//!
//! Each has its own bundle identifier, and so its own app-data, log and cache folders and
//! its own single-instance lock. A dev run must never touch the release app's folders, so the
//! shell checks it at start and the tests check the embedded configuration.

use std::path::Path;

/// The release app's bundle identifier (`tauri.conf.json`).
pub const RELEASE_IDENTIFIER: &str = "com.tinkermonkey.contextstudio";
/// The dev app's bundle identifier (`dev-identity.conf.json`).
pub const DEV_IDENTIFIER: &str = "com.tinkermonkey.contextstudio.dev";

/// Fails when this build runs as the wrong app, or keeps files in the wrong app's folders.
pub fn check(identifier: &str, debug_build: bool, folders: &[&Path]) -> Result<(), String> {
    let (kind, expected) = if debug_build {
        ("debug", DEV_IDENTIFIER)
    } else {
        ("release", RELEASE_IDENTIFIER)
    };
    if identifier != expected {
        return Err(format!(
            "a {kind} build has the identifier {identifier}, not {expected}"
        ));
    }
    for folder in folders {
        let names_release_app = folder
            .components()
            .any(|part| part.as_os_str() == RELEASE_IDENTIFIER);
        if debug_build && names_release_app {
            return Err(format!(
                "a debug build would use the release app's folder {}",
                folder.display()
            ));
        }
        if !debug_build && !names_release_app {
            return Err(format!(
                "a release build would use {}, outside the release app's folders",
                folder.display()
            ));
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::PathBuf;

    fn support_folder(id: &str) -> PathBuf {
        PathBuf::from("/Users/x/Library/Application Support").join(id)
    }

    #[test]
    fn the_embedded_configuration_matches_the_build() {
        let context = crate::context();
        let expected = if cfg!(debug_assertions) {
            DEV_IDENTIFIER
        } else {
            RELEASE_IDENTIFIER
        };
        assert_eq!(context.config().identifier, expected);
    }

    #[test]
    fn the_configuration_files_keep_the_two_identifiers() {
        let release: serde_json::Value =
            serde_json::from_str(include_str!("../tauri.conf.json")).unwrap();
        assert_eq!(release["identifier"], RELEASE_IDENTIFIER);
        let dev: serde_json::Value =
            serde_json::from_str(include_str!("../dev-identity.conf.json")).unwrap();
        assert_eq!(dev["identifier"], DEV_IDENTIFIER);
    }

    #[test]
    fn a_debug_build_with_the_dev_identifier_and_folders_passes() {
        let data = support_folder(DEV_IDENTIFIER);
        assert!(check(DEV_IDENTIFIER, true, &[&data]).is_ok());
    }

    #[test]
    fn a_debug_build_with_the_release_identifier_fails() {
        assert!(check(RELEASE_IDENTIFIER, true, &[]).is_err());
    }

    #[test]
    fn a_debug_build_in_the_release_folders_fails() {
        let data = support_folder(RELEASE_IDENTIFIER);
        assert!(check(DEV_IDENTIFIER, true, &[&data]).is_err());
        let logs = data.join("logs");
        assert!(check(DEV_IDENTIFIER, true, &[&logs]).is_err());
    }

    #[test]
    fn a_release_build_needs_the_release_identifier_and_folders() {
        let data = support_folder(RELEASE_IDENTIFIER);
        assert!(check(RELEASE_IDENTIFIER, false, &[&data]).is_ok());
        assert!(check(DEV_IDENTIFIER, false, &[&data]).is_err());
        let dev_data = support_folder(DEV_IDENTIFIER);
        assert!(check(RELEASE_IDENTIFIER, false, &[&dev_data]).is_err());
    }
}
