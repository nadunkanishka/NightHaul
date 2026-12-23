# 9. Pipeline

[All guides](README.md)

## What runs, and when

| Job | Runs on | When |
|-----|---------|------|
| **Project checks** | GitHub | Every pull request |
| **Unity tests** | Our runner PC | Every pull request, after the project checks pass |
| **SonarCloud** | SonarCloud | Every pull request. It is a separate GitHub app and not in our workflow files |
| **Release** | GitHub | Every pushed tag that starts with `v` |
| **Windows build** | Our runner PC | After Release |

The workflow files are `.github/workflows/ci.yml` and `.github/workflows/release.yml`. A new push to a pull request cancels the older run.

To start CI by hand, open **Actions > CI > Run workflow** on GitHub.

## Why Unity runs on our own PC

Unity no longer accepts free Personal licence files on other machines. GitHub's servers get `TimeStamp validation failed`. A PC with Unity already signed in has no such problem, and it keeps its imported assets, so later runs are quick.

No Unity password or licence is stored on GitHub.

## The runner PC

GitHub's runner program waits for jobs and runs them on the PC. While the PC is off or the runner is closed, Unity jobs wait in the queue. GitHub cancels them after 24 hours.

> [!WARNING]
> The runner runs code from pull requests on this PC. Remove it before making the repo public.

### Set it up

You need a PC with Unity, Git LFS and the GitHub CLI. Sign in to Windows as the user who has the Unity licence, and to GitHub with `gh auth login`.

1. On GitHub, open **Settings > Actions > Runners** and click **New self-hosted runner**.
2. Choose **Windows** and **x64**.
3. Run the **Download** commands shown there in PowerShell. Use the folder `D:\actions-runner`.
4. Run the `config.cmd` command shown there, with ` --labels unity --unattended` added at the end.
5. Start the runner, and leave its window open:

   ```
   D:\actions-runner\run.cmd
   ```

6. Make it start, minimised, each time you sign in to Windows:

   ```
   Set-Content "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup\github-runner.cmd" 'start "GitHub runner" /min D:\actions-runner\run.cmd'
   ```

The runner is ready when it prints `Listening for Jobs`. GitHub shows it as **Idle** in **Settings > Actions > Runners**.

### Remove it

1. Close the runner window.
2. Press **Win+R**, type `shell:startup` and delete `github-runner.cmd`.
3. On GitHub, open **Settings > Actions > Runners**, choose the runner and click **Remove**. Follow the steps shown.

## Read a failed run

1. Open the pull request and click the red check.
2. **Project checks:** the last lines name each bad file and why.
3. **Unity tests:** open the red step. To see which test failed, download `test-results` from the bottom of the run page and search the `.xml` files for `result="Failed"`.
4. Run the same check on your own PC, as in [Testing](07-testing.md).

Next: [Troubleshooting](10-troubleshooting.md)
