# Quick Start packs for OpenShift AI

Small AI apps that each solve one business problem. Each installs in a free Red Hat Developer Sandbox, with no GPU, no AI key and no terminal, and then shows you how to change it and make it yours.

**Start here: https://jfaett.github.io/openshift-ai-quick-start-packs/**

| App | What it does | Version |
| --- | --- | --- |
| [Handle a request](https://jfaett.github.io/openshift-ai-quick-start-packs/handle-a-request.html) | Clear the request pile, by the rules. | 1.1.1 |
| [Approve a discount](https://jfaett.github.io/openshift-ai-quick-start-packs/approve-a-discount.html) | Say yes to the right deals, right away. | 1.0.1 |
| [Handle a return](https://jfaett.github.io/openshift-ai-quick-start-packs/handle-a-return.html) | Answer every return in seconds, by the policy. | 1.1.1 |

An AI model reads each request and drafts the reply. Written rules make the decision, and anything unclear goes to a person. The rules and requests are fictional, so use made-up text while you try them.

## Install one

Open its page and follow the steps. You can also save its `.yaml` file and add it with **Import YAML** in the OpenShift console, or add `https://jfaett.github.io/openshift-ai-quick-start-packs/charts` to your project as a Helm chart repository.

## Good to know

- This is a prototype, not an official or supported Red Hat product.
- The model server is llama.cpp, a community project.
- These files are built from another repository. Changes made here are overwritten by the next build.
- The pages use the Red Hat Text and Display fonts, under the Open Font License in `RedHatFont-LICENSE.txt`.
