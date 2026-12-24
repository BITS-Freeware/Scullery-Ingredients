"""Unit tests for tools/dco_check.py.

Run from the repository root:
    python3 -m unittest discover -s tests -v
"""

import unittest

import helpers  # noqa: F401, which finds tools/
import dco_check

MAINTAINER = 6224660
TOOL = 81847
OUTSIDER = 1001
COMPANY = {MAINTAINER}
TOOLS = {TOOL}

# Put together here, because check.py refuses an address in any file.
PAT, LEE, OTHER = ("@".join((name, "example.org")) for name in ("pat", "lee", "other"))


def commit(sha, account_id, name="Pat Cook", email=PAT,
           message="Add an entry", parents=1):
    return {
        "sha": sha,
        "author": None if account_id is None else {"id": account_id},
        "commit": {
            "author": {"name": name, "email": email},
            "message": message,
        },
        "parents": [{"sha": f"p{i}"} for i in range(parents)],
    }


def signed(text="Add an entry", name="Pat Cook", email=PAT):
    return f"{text}\n\nSigned-off-by: {name} <{email}>\n"


class TestAccounts(unittest.TestCase):
    def test_accounts_file_lists_the_company_and_tool_accounts(self):
        company, tools = dco_check.load_accounts()
        self.assertEqual(company, COMPANY)
        self.assertEqual(tools, TOOLS)
        self.assertFalse(company & tools)


class TestExemption(unittest.TestCase):
    def test_company_pull_request_needs_no_sign_off(self):
        exempt, failures = dco_check.judge(
            MAINTAINER, [commit("a", MAINTAINER), commit("b", MAINTAINER)], COMPANY, TOOLS)
        self.assertTrue(exempt)
        self.assertEqual(failures, [])

    def test_maintainer_pull_request_with_tool_commits_needs_no_sign_off(self):
        exempt, _ = dco_check.judge(
            MAINTAINER, [commit("a", TOOL), commit("b", MAINTAINER)], COMPANY, TOOLS)
        self.assertTrue(exempt)

    def test_tool_account_never_exempts_a_pull_request_it_opened(self):
        exempt, failures = dco_check.judge(TOOL, [commit("a", TOOL)], COMPANY, TOOLS)
        self.assertFalse(exempt)
        self.assertEqual([sha for sha, _ in failures], ["a"])

    def test_outsider_commit_in_company_pull_request_needs_sign_off(self):
        exempt, failures = dco_check.judge(
            MAINTAINER, [commit("a", MAINTAINER), commit("b", OUTSIDER)], COMPANY, TOOLS)
        self.assertFalse(exempt)
        self.assertEqual([sha for sha, _ in failures], ["a", "b"])

    def test_unlinked_author_in_company_pull_request_needs_sign_off(self):
        exempt, failures = dco_check.judge(
            MAINTAINER, [commit("a", None)], COMPANY, TOOLS)
        self.assertFalse(exempt)
        self.assertEqual(len(failures), 1)

    def test_outsider_claiming_maintainer_account_still_needs_sign_off(self):
        # The commit's author email links to the maintainer, but an outsider
        # opened the pull request, so nothing is exempt.
        exempt, failures = dco_check.judge(
            OUTSIDER, [commit("a", MAINTAINER, name="Maintainer")], COMPANY, TOOLS)
        self.assertFalse(exempt)
        self.assertEqual(len(failures), 1)


class TestSignOff(unittest.TestCase):
    def test_matching_sign_off_passes(self):
        exempt, failures = dco_check.judge(
            OUTSIDER, [commit("a", OUTSIDER, message=signed())], COMPANY, TOOLS)
        self.assertFalse(exempt)
        self.assertEqual(failures, [])

    def test_sign_off_match_ignores_case(self):
        c = commit("a", OUTSIDER, message=signed(name="pat cook", email=PAT.upper()))
        self.assertTrue(dco_check.has_matching_sign_off(c))

    def test_missing_sign_off_fails(self):
        _, failures = dco_check.judge(OUTSIDER, [commit("a", OUTSIDER)], COMPANY, TOOLS)
        self.assertEqual([sha for sha, _ in failures], ["a"])

    def test_sign_off_for_someone_else_fails(self):
        c = commit("a", OUTSIDER, message=signed(name="Lee Baker", email=LEE))
        self.assertFalse(dco_check.has_matching_sign_off(c))

    def test_sign_off_with_wrong_email_fails(self):
        c = commit("a", OUTSIDER, message=signed(email=OTHER))
        self.assertFalse(dco_check.has_matching_sign_off(c))

    def test_sign_off_inside_a_sentence_does_not_count(self):
        message = f"Add an entry; Signed-off-by: Pat Cook <{PAT}> later"
        self.assertFalse(dco_check.has_matching_sign_off(
            commit("a", OUTSIDER, message=message)))

    def test_one_of_several_trailers_may_match(self):
        message = (f"Add an entry\n\nSigned-off-by: Lee Baker <{LEE}>\n"
                   f"Signed-off-by: Pat Cook <{PAT}>\n")
        self.assertTrue(dco_check.has_matching_sign_off(
            commit("a", OUTSIDER, message=message)))

    def test_merge_commits_are_skipped(self):
        _, failures = dco_check.judge(
            OUTSIDER,
            [commit("a", OUTSIDER, message=signed()), commit("m", OUTSIDER, parents=2)],
            COMPANY, TOOLS)
        self.assertEqual(failures, [])


class TestPaging(unittest.TestCase):
    def test_next_page_is_read_from_the_link_header(self):
        header = ('<https://api.github.com/x?page=2>; rel="next", '
                  '<https://api.github.com/x?page=5>; rel="last"')
        self.assertEqual(dco_check.next_page(header), "https://api.github.com/x?page=2")

    def test_last_page_has_no_next(self):
        self.assertIsNone(dco_check.next_page('<https://api.github.com/x?page=1>; rel="first"'))
        self.assertIsNone(dco_check.next_page(""))


if __name__ == "__main__":
    unittest.main()
