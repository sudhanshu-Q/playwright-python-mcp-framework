# Changelog

All notable changes to this framework are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses semantic versioning.

## [Unreleased]

### Added

- Playwright UI test framework.
- Playwright API test framework.
- Smoke, sanity, and regression pytest markers.
- Dashboard test runner for UI and API testcases.
- Individual and full-suite test execution from the dashboard.
- Playwright trace, pytest HTML, Allure, log, and screenshot artifacts.
- Automatic failure screenshot and error attachments.
- Automatic three-retry rerun support.
- GitHub Actions test workflow for the `main` branch.
- Pull request and commit templates.

### Changed

- Test reports use testcase or suite names instead of a fixed YouTube report name.
- Framework, testcase, screenshot, trace, and report artifacts are stored in dedicated folders.

## Release Format

Each released version should contain:

- **Added**: New framework or test capability.
- **Changed**: Improvements or behavioral updates.
- **Fixed**: Corrected defects.
- **Deprecated**: Features planned for removal.
- **Removed**: Features removed in this release.
- **Security**: Security fixes.
- **Testing**: Suites and verification commands executed.

## Creating a Release

1. Merge the completed changes into `main`.
2. Update this file under the relevant release version.
3. Create and push an annotated tag:

```powershell
 git tag -a v1.0.0 -m "Release v1.0.0"
 git push origin v1.0.0
```

4. GitHub Actions creates the release and generated notes automatically.

## Example

```markdown
## [1.0.0] - 2026-12-24

### Added
- Added UI and API dashboard test execution.
- Added automatic failure screenshots and error attachments.

### Fixed
- Fixed dashboard report paths after folder relocation.

### Testing
- `python -m pytest -m smoke`
- `python -m pytest -m sanity`
- `python -m pytest -m regression`
```
