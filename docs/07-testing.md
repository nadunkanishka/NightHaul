# 7. Testing

[All guides](README.md)

## Run the tests in Unity

1. Open **Window > General > Test Runner**.
2. Open the **EditMode** or **PlayMode** tab.
3. Click **Run All**.

## Run them from PowerShell

Close the project in Unity first. Only one Unity can have it open.

```
Start-Process -Wait "C:\Program Files\Unity\Hub\Editor\6000.6.7f1\Editor\Unity.exe" "-batchmode -projectPath . -runTests -testPlatform EditMode -testResults EditMode.xml -logFile EditMode.log"
```

For the PlayMode tests, change `EditMode` to `PlayMode` in all three places. The result is in the `.xml` file. Do not commit it or the `.log` file.

## Run the project checks

These need only Python and Git:

```
python Tools/check_project.py
```

They look for:

- Missing `.meta` files, and `.meta` files whose asset is gone
- Two assets with the same GUID
- Broken JSON or Python files
- Leftover merge conflict markers
- Broken links between the Markdown files, and to their pictures
- Files that should be in Git LFS and are not

Only files that Git tracks are checked, so run `git add` first.

## What the tests cover

| PlayMode test | Checks |
|---------------|--------|
| `FirstSceneOpensWithACamera` | The first scene in the build list opens and has a camera |

There are no EditMode tests yet.

Next: [Git and releases](08-git-and-releases.md)
