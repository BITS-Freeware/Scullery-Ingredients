# Contributing

Corrections are welcome, above all where an entry misses an allergen.

## Report a Problem

Open an issue with the "Report a problem with an ingredient" form. You don't need to know how the files work.

Issues are public. Please leave out names, contact details, and anything about anyone's health. For a private report, write to Bristlecone IT Services, LLC, PO Box 296, Townsend, TN 37882.

We aim to answer within 5 business days. An entry that misses an allergen comes first: once we confirm the error, we aim to correct it here within 2 business days and to publish a corrected release. An app that uses this data shows the correction only after the app itself is updated, so always read the label.

If someone makes a credible claim that an entry was copied or misuses a trademark, we take the material out while we look into it.

## Suggest a Change

You can also open a pull request. Read [the rules for the data](docs/ROADMAP.md#rules-that-never-bend) first, and keep to one kind of change in each pull request.

- **Every allergen and every weight needs a source** that you opened and read for this change. Memory isn't a source, and neither is an answer from an AI tool.
- **Use only the sources that the rules allow.** Take the fact, never the wording or the table.
- **Don't copy** from another app's or site's ingredient list, a cookbook, a shop, a package, Wikipedia's text, or Open Food Facts. That includes working through such a list and rewording it.
- **Never write that a food is safe for someone or free from an allergen.**
- **Leave out brand names.** To suggest one that cooks write as an ingredient, open an issue.
- **No photos or logos.**

A maintainer reviews every change and may edit or decline it.

## License of Your Contribution

By opening a pull request, you agree that:

- your contribution to the data and the documentation is dedicated to the public domain under [CC0 1.0](LICENSE); and
- your contribution to the code is licensed under the [MIT License](LICENSE-CODE).

[LICENSE](LICENSE) says which files are which. Git's history shows who made each change.

## Sign-Off

Sign off every commit. The line certifies the [Developer Certificate of Origin 1.1](https://developercertificate.org/) for the terms above. In short, it says that you wrote the contribution or otherwise have the right to submit it under those terms.

`git commit -s` adds the line for you:

```
Signed-off-by: Your Name <the address on the commit>
```

The name and address must match the commit's author. Both become public for good, so consider using the private "noreply" address that GitHub offers in your email settings.

The `dco` check fails until every commit carries the line. To add it to every commit on your branch, run `git rebase --signoff origin/main`, and push with `--force-with-lease`.

Commits from Bristlecone IT Services, LLC's own accounts carry no sign-off, because the company publishes that work itself under the same terms. The check recognizes those accounts by their GitHub account, never by a name or an address in a commit.
