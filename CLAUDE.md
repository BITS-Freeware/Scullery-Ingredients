# Claude in This Repository

This is a public repository. Read [docs/ROADMAP.md](docs/ROADMAP.md) before anything else, then [STATUS.md](STATUS.md). They are the source of truth; once added, `docs/STYLE.md` and `CONTRIBUTING.md` are too. Keep this file short.

- Call the user **Mahler**. The files here say "the maintainer".
- Change this repository by pull request, never by a push to `main`. Commit messages and pull requests describe the change and nothing else.
- Never edit `seed/`. It is the starting data, kept to compare against.
- An allergen claim or a weight needs a source that was opened for this work. Memory is not a source ([Rules that never bend](docs/ROADMAP.md#rules-that-never-bend)).
- Every ingredient states the basis of its contents. One whose basis is `unknown` is built with a mark, and no release holds one until the app reads the mark.
- Entries are kinds of food. No brand name goes in an entry, and a trade name goes in `catalogue/trade-names.json` only after Mahler's review.
- Stop and ask Mahler before anything that loosens an allergen, retires an entry, adds a kind of field, adds a trade name, or makes a release ([How to work](docs/ROADMAP.md#how-to-work)).
- Stop at every checkpoint ([Checkpoints](docs/ROADMAP.md#checkpoints)), and write what you learn between them in `docs/LESSONS.md`. A checkpoint proposes changes to the rules and never makes them.
- Never copy from another app's ingredient list, a cookbook, a shop, Wikipedia's text, or Open Food Facts.
- The license, the contribution terms, and `README.md` from Allergens down are counsel's words. Don't edit them without Mahler: `LICENSE`, `LICENSE-CODE`, `TRADEMARKS.md`, `CONTRIBUTING.md`, the notice in `catalogue/README.md`, and the issue and pull request templates.
- A squash commit's body keeps every `Signed-off-by` line and holds nothing else. Those lines are the one place an email address belongs.
- Never commit secrets, tokens, `.env` contents, or signing keys.
- Nothing here names internal machines, teams, tools, or private projects, links to private systems, or carries an email address. That covers files, commits, pull requests, issues, and branch names.
- Write in plain US English with the serial comma.
