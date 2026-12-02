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

/// The identifier in the `Info.plist` of the app bundle the executable runs from, if it does.
/// macOS names the WebKit data and cache folders after it, not after the embedded configuration.
pub fn bundle_identifier(executable: &Path) -> Option<String> {
    let plist = executable.parent()?.parent()?.join("Info.plist");
    let text = std::fs::read_to_string(plist).ok()?;
    let after_key = text.split("<key>CFBundleIdentifier</key>").nth(1)?;
    let value = after_key.split("<string>").nth(1)?;
    Some(value.split("</string>").next()?.trim().to_string())
}

/// Fails when the bundle the shell runs from has another identifier than the build embeds,
/// which happens when `tauri build --debug` runs without `--config src-tauri/dev-identity.conf.json`.
pub fn check_bundle(executable: &Path, identifier: &str) -> Result<(), String> {
    match bundle_identifier(executable) {
        Some(bundle) if bundle != identifier => Err(format!(
            "the app bundle's Info.plist has the identifier {bundle}, but this build is {identifier} \
             (bundle a debug build with --config src-tauri/dev-identity.conf.json)"
        )),
        _ => Ok(()),
    }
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

    fn bundle_with_identifier(id: &str) -> tempfile::TempDir {
        let bundle = tempfile::tempdir().unwrap();
        std::fs::create_dir_all(bundle.path().join("MacOS")).unwrap();
        std::fs::write(
            bundle.path().join("Info.plist"),
            format!(
                "<dict>\n  <key>CFBundleName</key>\n  <string>Context Studio</string>\n  \
                 <key>CFBundleIdentifier</key>\n  <string>{id}</string>\n</dict>"
            ),
        )
        .unwrap();
        bundle
    }

    #[test]
    fn the_bundle_identifier_is_read_from_the_info_plist() {
        let bundle = bundle_with_identifier(DEV_IDENTIFIER);
        let executable = bundle.path().join("MacOS/context-studio-app");
        assert_eq!(
            bundle_identifier(&executable).as_deref(),
            Some(DEV_IDENTIFIER)
        );
    }

    #[test]
    fn a_bundle_with_the_other_identifier_fails() {
        let bundle = bundle_with_identifier(RELEASE_IDENTIFIER);
        let executable = bundle.path().join("MacOS/context-studio-app");
        assert!(check_bundle(&executable, DEV_IDENTIFIER).is_err());
        assert!(check_bundle(&executable, RELEASE_IDENTIFIER).is_ok());
    }

    #[test]
    fn a_run_outside_a_bundle_passes() {
        let nowhere = tempfile::tempdir().unwrap();
        assert!(check_bundle(&nowhere.path().join("target/debug/app"), DEV_IDENTIFIER).is_ok());
    }
}
