# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [4.0.0] - 2026-08-04

This changelog starts here — prior history was tracked only through commit
messages, with no tags or GitHub Releases. The summary below is reconstructed
from the commit log leading up to this release and is intentionally high
level where individual commit messages didn't give enough detail to describe
precisely.

### Added
- Native achievement/trophy tracking (recent unlocks, gamerscore, and
  per-platform backfill) for Steam, Xbox, and PlayStation.
- Full game library scan, tracking total achievements/trophies and
  completion percentage across a player's entire library, with a manual
  refresh button.
- Native content rating (ESRB/age rating) lookups reusing existing platform
  credentials, plus manual content rating overrides.
- Console-specific title identifiers and additional game title cleanup
  rules to reduce duplicate/messy entries.

### Changed
- Adjusted Xbox completion-percentage calculation and backfill methodology.
- Improved handling of the order of operations for title overrides,
  cleanups, and exclusions.
- Removed "Trophies" from PlayStation titles and removed Xbox console tags
  for cleaner display names.
- Increased Xbox request timeout and adjusted Discord tracking for Xbox and
  PlayStation.

### Fixed
- Fixed several sources of incorrect Xbox achievement/completion data,
  including games incorrectly showing 100% or "None%".
- Fixed image overrides for achievements and title overrides used by
  achievement tracking.
- Various title-cleanup and rename-function fixes for games with
  inconsistent or uncleaned names.

## [Older versions]

Versions prior to 4.0.0 were released as incremental "Version bump"/"Bump"
commits without corresponding changelog entries, tags, or GitHub Releases.
Notable work in that history (not individually versioned) included the
initial unified master sensor, Discord Rich Presence tracking, PC
sub-master sensor with smart platform yielding, drop-out and ghosting
protection, playtime analytics, SteamGridDB cover art, custom avatars,
per-player Home Assistant devices, and the underlying config flow / options
menu. See `git log` for the full commit history.

<!--
No git tags or GitHub Releases exist yet for this project, so version
entries above are not linked to comparison URLs. Once tags start being
created, add standard Keep a Changelog link references here, e.g.:
[Unreleased]: https://github.com/adamjthompson/Gaming-Status/compare/v4.0.0...HEAD
[4.0.0]: https://github.com/adamjthompson/Gaming-Status/releases/tag/v4.0.0
-->
