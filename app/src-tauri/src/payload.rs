//! Where the shell finds what it runs: a Python interpreter, the server, the built UI
//! and (optionally) the embedding model.
//!
//! The seam for the build script (#1722): put these in `app/payload/`, which Tauri copies
//! into the app bundle as `Contents/Resources/payload/`:
//!
//! ```text
//! payload/python/bin/python3        the bundled interpreter, with the server's packages
//! payload/server/desktop_entry.py   the server (the contents of local-server/)
//! payload/ui/                       the built UI (ux/dist)
//! payload/model/                    the embedding model: its ONNX export and tokenizer (optional)
//! ```
//!
//! A debug build that finds no `python/bin/python3` there runs against the repository
//! checkout instead: `local-server/.venv`, `local-server/desktop_entry.py` and `ux/dist`.
//! A release build never does; without a payload it shows the error page.

use std::path::{Path, PathBuf};

const BUNDLED_PYTHON: &str = "python/bin/python3";
const CHECKOUT_PYTHON: &str = "local-server/.venv/bin/python";

/// What to run, and from where.
#[derive(Debug, PartialEq, Eq)]
pub struct Payload {
    pub python: PathBuf,
    pub entry: PathBuf,
    pub ui_dir: PathBuf,
    pub model_dir: Option<PathBuf>,
    pub source: PayloadSource,
}

#[derive(Debug, PartialEq, Eq, Clone, Copy)]
pub enum PayloadSource {
    Bundle,
    Checkout,
}

/// Find the payload: the bundle's in `resource_dir`, else (debug builds pass `checkout`) the repository.
pub fn locate(resource_dir: &Path, checkout: Option<&Path>) -> Result<Payload, String> {
    let bundle = resource_dir.join("payload");
    if bundle.join(BUNDLED_PYTHON).is_file() {
        return from_bundle(&bundle);
    }
    match checkout {
        Some(root) if root.join(CHECKOUT_PYTHON).exists() => from_checkout(root),
        Some(root) => Err(format!(
            "No payload in {} and no Python at {}. Run ./dev.sh --setup in the repository.",
            bundle.display(),
            root.join(CHECKOUT_PYTHON).display()
        )),
        None => Err(format!(
            "The app is missing its server: no {} in {}.",
            BUNDLED_PYTHON,
            bundle.display()
        )),
    }
}

fn from_bundle(bundle: &Path) -> Result<Payload, String> {
    complete(Payload {
        python: bundle.join(BUNDLED_PYTHON),
        entry: bundle.join("server/desktop_entry.py"),
        ui_dir: bundle.join("ui"),
        model_dir: Some(bundle.join("model")).filter(|dir| dir.is_dir()),
        source: PayloadSource::Bundle,
    })
}

fn from_checkout(root: &Path) -> Result<Payload, String> {
    complete(Payload {
        python: root.join(CHECKOUT_PYTHON),
        entry: root.join("local-server/desktop_entry.py"),
        ui_dir: root.join("ux/dist"),
        model_dir: None,
        source: PayloadSource::Checkout,
    })
}

/// The payload when its entry point and UI exist; else a message naming what is missing.
fn complete(payload: Payload) -> Result<Payload, String> {
    if !payload.entry.is_file() {
        return Err(format!(
            "The server entry point is missing: {}",
            payload.entry.display()
        ));
    }
    if !payload.ui_dir.is_dir() {
        let hint = match payload.source {
            PayloadSource::Checkout => " Build it with `npm run build` in ux/.",
            PayloadSource::Bundle => "",
        };
        return Err(format!(
            "The built UI is missing: {}.{hint}",
            payload.ui_dir.display()
        ));
    }
    Ok(payload)
}

/// The repository root, for a debug build run from the checkout it was built in.
pub fn checkout_root() -> Option<PathBuf> {
    if !cfg!(debug_assertions) {
        return None;
    }
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .canonicalize()
        .ok()
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    fn touch(path: &Path) {
        fs::create_dir_all(path.parent().unwrap()).unwrap();
        fs::write(path, "").unwrap();
    }

    fn bundle(resources: &Path, with_model: bool) {
        let payload = resources.join("payload");
        touch(&payload.join("python/bin/python3"));
        touch(&payload.join("server/desktop_entry.py"));
        fs::create_dir_all(payload.join("ui")).unwrap();
        if with_model {
            fs::create_dir_all(payload.join("model")).unwrap();
        }
    }

    fn checkout(root: &Path, with_ui: bool) {
        touch(&root.join("local-server/.venv/bin/python"));
        touch(&root.join("local-server/desktop_entry.py"));
        if with_ui {
            fs::create_dir_all(root.join("ux/dist")).unwrap();
        }
    }

    #[test]
    fn uses_the_bundle_with_its_model() {
        let resources = tempfile::tempdir().unwrap();
        bundle(resources.path(), true);
        let payload = locate(resources.path(), None).unwrap();
        assert_eq!(payload.source, PayloadSource::Bundle);
        assert!(payload.python.ends_with("payload/python/bin/python3"));
        assert!(payload.entry.ends_with("payload/server/desktop_entry.py"));
        assert!(payload.ui_dir.ends_with("payload/ui"));
        assert!(payload.model_dir.unwrap().ends_with("payload/model"));
    }

    #[test]
    fn bundle_without_a_model_passes_none() {
        let resources = tempfile::tempdir().unwrap();
        bundle(resources.path(), false);
        assert_eq!(locate(resources.path(), None).unwrap().model_dir, None);
    }

    #[test]
    fn bundle_wins_over_the_checkout() {
        let resources = tempfile::tempdir().unwrap();
        let root = tempfile::tempdir().unwrap();
        bundle(resources.path(), false);
        checkout(root.path(), true);
        let payload = locate(resources.path(), Some(root.path())).unwrap();
        assert_eq!(payload.source, PayloadSource::Bundle);
    }

    #[test]
    fn falls_back_to_the_checkout_when_allowed() {
        let resources = tempfile::tempdir().unwrap();
        let root = tempfile::tempdir().unwrap();
        // the empty app/payload/ folder Tauri copies is not a payload
        fs::create_dir_all(resources.path().join("payload")).unwrap();
        checkout(root.path(), true);
        let payload = locate(resources.path(), Some(root.path())).unwrap();
        assert_eq!(payload.source, PayloadSource::Checkout);
        assert!(payload.python.ends_with("local-server/.venv/bin/python"));
        assert!(payload.ui_dir.ends_with("ux/dist"));
        assert_eq!(payload.model_dir, None);
    }

    #[test]
    fn release_builds_do_not_fall_back() {
        let resources = tempfile::tempdir().unwrap();
        let error = locate(resources.path(), None).unwrap_err();
        assert!(error.contains("missing its server"), "{error}");
    }

    #[test]
    fn says_what_a_broken_checkout_lacks() {
        let resources = tempfile::tempdir().unwrap();
        let root = tempfile::tempdir().unwrap();
        let error = locate(resources.path(), Some(root.path())).unwrap_err();
        assert!(error.contains("dev.sh --setup"), "{error}");

        checkout(root.path(), false);
        let error = locate(resources.path(), Some(root.path())).unwrap_err();
        assert!(error.contains("npm run build"), "{error}");
    }

    #[test]
    fn says_what_a_broken_bundle_lacks() {
        let resources = tempfile::tempdir().unwrap();
        touch(&resources.path().join("payload/python/bin/python3"));
        let error = locate(resources.path(), None).unwrap_err();
        assert!(error.contains("desktop_entry.py"), "{error}");

        touch(&resources.path().join("payload/server/desktop_entry.py"));
        let error = locate(resources.path(), None).unwrap_err();
        assert!(error.contains("ui"), "{error}");
    }
}
