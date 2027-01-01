# Take it to your team

One file is one app. Change the file, get the change checked and approved, and OpenShift installs it. Undo works the same way.

This is a first taste, small enough for a free Developer Sandbox. For a real cluster and whole teams, see [the golden path](https://github.com/LoganCorderRedHat/OpenShift_AI_Golden_Paths), a separate demo by Logan Corder. The apps here do not connect to it yet. This folder keeps its name because running apps follow files in it by address.

[See a change go through](https://jfaett.github.io/openshift-ai-quick-start-packs/golden-path.html)

## What is here

| Path | What it does |
| --- | --- |
| `development/` | One file for each app in development |
| `production/` | The same files, copied here once they work |
| `checks/check.py` | Says whether a change is ready to merge, and which answers it changes |
| `gitops/follow-git.yaml` | Follows one file from a free Developer Sandbox |
| `gitops/applicationset.yaml` | Follows every file on your own cluster, with Red Hat OpenShift GitOps |
| `developer-hub/` | A form for Red Hat Developer Hub that opens the pull request |

## Change an app

1. Edit its file in `development/` and open a pull request.
2. Read the check. It runs the app's own code against each row in `expect`. If an answer changes, it stops until you change that row too, so the reviewer sees it.
3. Ask a teammate to review, then merge. The app follows.
4. To undo it, revert the merged pull request.

To release an app, copy its file to `production/` in a second pull request. The check accepts only what development already has.

The checks cover rules, settings and what gets installed. They do not run the AI model, so try a few requests in development before you copy a file to production.

## Use it for your team

1. [Import a copy](https://github.com/new/import) of `https://github.com/jfaett/openshift-ai-quick-start-packs`. Don't use Fork, because GitHub then offers to send your pull requests here. Keep the copy public if a Sandbox will follow it.
2. Replace `@jfaett` in `.github/CODEOWNERS`, and `jfaett/openshift-ai-quick-start-packs` in the `gitops` and `developer-hub` files. Leave the `jfaett.github.io` addresses unless you host the charts yourself.
3. In GitHub, protect `main`. Require a pull request, the check named "Check the apps", and a review from code owners. Until you do, the check gives advice and nothing stops a merge.
4. In a Sandbox, use the [team page](https://jfaett.github.io/openshift-ai-quick-start-packs/golden-path.html) to fill in `follow-git.yaml`. On your own cluster, ask an administrator to add `applicationset.yaml`. It needs OpenShift GitOps and OpenShift AI, and a little over 1 CPU free for each app, up to 4 when busy.

Whoever can merge to `main` can change the apps that follow it.

## What has been tested

| Part | Status |
| --- | --- |
| Checks | Run on every pull request here |
| `follow-git.yaml` | Run live in a Developer Sandbox. With pack 1.2.1, a merged rule change was answering requests within 30 seconds, and none failed. A new pack version also arrived cleanly. Version 1.3.1 was taken over from a fresh install in about 25 seconds, with no error page |
| `applicationset.yaml` | Created, updated, repaired, promoted and removed apps with Argo CD 3.2.0 and a real Kubernetes API, without running the apps. Not yet run with OpenShift GitOps on an OpenShift cluster |
| Developer Hub form | Passes the Backstage template schema, and its output passes the checks. Not yet run in Developer Hub |
