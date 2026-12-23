# 8. Git and releases

[All guides](README.md)

## Branches

| Branch | For |
|--------|-----|
| `main` | Released versions only. Every version tag points here |
| `dev` | Work in progress. This is the default branch |
| `feat/...`, `fix/...`, `docs/...` | One change each. Start from `dev` and merge back into it |

Nothing is pushed straight to `main` or `dev`. Every change goes through a pull request.

## Make a change

1. Get the latest `dev`:

   ```
   git switch dev
   git pull
   ```

2. Make a branch:

   ```
   git switch -c feat/truck-horn
   ```

3. Make the change. Run the tests.
4. If players would notice it, add a line under `[Unreleased]` in `CHANGELOG.md`.
5. If a guide in `docs/` is now wrong, fix it.
6. Commit with a short message that says what changed:

   ```
   git add <files>
   git commit -m "feat(truck): add a horn"
   ```

7. Push, then open a pull request into `dev`. `Tools\pr.cmd` also starts the [test runner](09-pipeline.md#the-runner-pc):

   ```
   git push -u origin feat/truck-horn
   Tools\pr.cmd
   ```

8. Wait until **every** check is green, then merge.

> [!WARNING]
> GitHub does not block a merge when a check is red, because that needs a paid plan for private repos. Look before you merge.

When you add or move an asset, commit its `.meta` file with it.

## Versions

Versions follow [Semantic Versioning](https://semver.org/) and the project phases:

| Version | Milestone |
|---------|-----------|
| `v0.1.0` | 1 Driving prototype |
| `v0.2.0` | 2 Co-op prototype |
| `v0.3.0` | 3 One complete night |
| `v0.4.0` | 4 Store page and demo |
| `v0.5.0` | 5 Full production |
| `v1.0.0` | 6 Release |

Raise the last number, such as `v0.1.1`, for fixes and small updates between milestones. Versions below `v1.0.0` are marked as pre-releases on GitHub.

## Making a release

1. On a new branch, move the `[Unreleased]` notes in `CHANGELOG.md` under the new version and date. Merge it into `dev` through a pull request.
2. Open a pull request from `dev` into `main`, and merge it when it is green.
3. Start the [runner](09-pipeline.md#the-runner-pc) if it is off:

   ```
   D:\actions-runner\run.cmd
   ```

4. Tag `main` and push the tag:

   ```
   git switch main
   git pull
   git tag -a v0.1.0 -m "v0.1.0: driving prototype"
   git push origin v0.1.0
   ```

5. Watch the **Release** action on GitHub. It creates the release with notes from the merged pull requests, then builds the game and attaches the Windows zip.
6. Download the zip and check that the game starts.

Next: [Pipeline](09-pipeline.md)
