# Night Haul

A co-op night trucking horror game, made in Unity 6.6 (6000.6.7f1, URP).

## Setup

1. Install Git and Git LFS.
2. Clone the repo: `git clone https://github.com/nadunkanishka/NightHaul.git`
3. Run `git lfs install` once on your computer.
4. Open the folder in Unity Hub with Unity 6.6 (6000.6.7f1).

Big files (images, models, audio) are stored with Git LFS. See `.gitattributes`.

## Branches

- `main`: released versions only. Every version tag points to a commit on `main`.
- `dev`: work in progress. This is the default branch.
- Feature branches such as `feat/truck-physics` or `fix/log-jitter` start from `dev` and merge back through a pull request.

## Versions

Versions follow [Semantic Versioning](https://semver.org/) and track the project phases:

| Version | Milestone |
|---------|-----------|
| `v0.1.0` | 1 Driving prototype |
| `v0.2.0` | 2 Co-op prototype |
| `v0.3.0` | 3 One complete night |
| `v0.4.0` | 4 Store page and demo |
| `v0.5.0` | 5 Full production |
| `v1.0.0` | 6 Release |

Bump the last number (`v0.1.1`) for fixes and small updates between milestones.
Versions below `v1.0.0` are marked as pre-releases on GitHub.

## Making a release

1. On `dev`, move the `[Unreleased]` notes in `CHANGELOG.md` under the new version (through a pull request).
2. Merge `dev` into `main` through a pull request.
3. Tag `main` and push the tag:

   ```
   git switch main
   git pull
   git tag -a v0.1.0 -m "v0.1.0: driving prototype"
   git push origin v0.1.0
   ```

4. The `Release` GitHub Action creates the release with notes from the merged pull requests.
