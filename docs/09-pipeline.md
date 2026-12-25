# 9. Pipeline

[All guides](README.md)

```mermaid
flowchart LR
    A[Pull request to dev] --> B[Project checks]
    B --> C[Unity tests]
    A --> D[SonarCloud]
    C --> E[Merge to dev]
    D --> E
    E --> F[Pull request to main]
    F --> G["Push a version tag"]
    G --> H[Release]
    H --> I[Windows build]
```

A pull request into `main` runs the same checks as one into `dev`.

## What runs, and when

| Job | Runs on | When |
|-----|---------|------|
| **Project checks** | GitHub | Every pull request |
| **Unity tests** | Our runner PC | Every pull request, after the project checks pass. It also [checks the Blender models](07-testing.md#check-the-blender-models) of the trucks, trailers and cargo, which takes about 2 minutes |
| **SonarCloud** | SonarCloud | Every pull request. It is a separate GitHub app and not in our workflow files |
| **Release** | GitHub | Every pushed tag that starts with `v` |
| **Windows build** | Our runner PC | After Release |

The workflow files are `.github/workflows/ci.yml` and `.github/workflows/release.yml`. A new push to a pull request cancels the older run.

To start CI by hand, open **Actions > CI > Run workflow** on GitHub.

## Why Unity runs on our own PC

Unity no longer accepts free Personal licence files on other machines. GitHub's servers get `TimeStamp validation failed`. A PC with Unity already signed in has no such problem, and it keeps its imported assets, so later runs are quick.

No Unity password or licence is stored on GitHub.

## The runner PC

GitHub's runner program waits for jobs and runs them on the PC. It does not start with Windows. `Tools\pr.cmd` opens a pull request and starts it hidden, with no window, if it is not running. It then stays on until you sign out or stop it:

```
taskkill /F /IM Runner.Listener.exe
```

Stopping it during a job cancels the tests. If you start it again right away, it can take a few minutes to connect.

While the runner is off, Unity jobs wait in the queue, and GitHub cancels them after 24 hours. Start it yourself with `D:\actions-runner\run.cmd` if you open a pull request on the website, push to an older one, or make a release.

> [!WARNING]
> The runner runs code from pull requests on this PC, and the repo is public, so a stranger can open one. GitHub waits for our approval before it runs any pull request from outside the project. Read all of the code before you approve it. The setting is **Settings > Actions > General > Approval for running fork pull request workflows from contributors**. Keep it on **Require approval for all external contributors**.

### Set it up

You need a PC with Unity, Blender 5.2, Git LFS and the GitHub CLI. Install Blender in its normal folder. Sign in to Windows as the user who has the Unity licence, and to GitHub with `gh auth login`.

1. On GitHub, open **Settings > Actions > Runners** and click **New self-hosted runner**.
2. Choose **Windows** and **x64**.
3. Run the **Download** commands shown there in PowerShell. Use the folder `D:\actions-runner`.
4. Run the `config.cmd` command shown there, with ` --labels unity --unattended` added at the end.
5. Start the runner to test it:

   ```
   D:\actions-runner\run.cmd
   ```

The runner is ready when it prints `Listening for Jobs`. GitHub shows it as **Idle** in **Settings > Actions > Runners**.

### Remove it

1. Stop the runner with the `taskkill` command above.
2. On GitHub, open **Settings > Actions > Runners**, choose the runner and click **Remove**. Follow the steps shown.

## Read a failed run

1. Open the pull request and click the red check.
2. **Project checks:** the last lines name each bad file and why.
3. **Unity tests:** open the red step. To see which test failed, download `test-results` from the bottom of the run page and search the `.xml` files for `result="Failed"`.
4. Run the same check on your own PC, as in [Testing](07-testing.md).

Next: [Troubleshooting](10-troubleshooting.md)
