import io
import json
import unittest
from urllib.error import HTTPError, URLError
from unittest.mock import patch, MagicMock
import repository_maintenance as m

class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.sha="a"*40
        self.base="b"*40
        self.merge="c"*40
        self.branch={"name":"design/test","commit":{"sha":self.sha},"protected":False}
        self.pr={"number":9,"state":"closed","merged_at":None,
                 "head":{"ref":"design/test","sha":self.sha,"repo":{"full_name":m.REPO}},
                 "base":{"ref":"main","repo":{"full_name":m.REPO}}}
        self.trees={self.merge:("tree",self.base)}
    def decide(self, opened=None):
        return m.eligible_branch(self.branch,self.pr,opened or set(),self.trees,
                                 lambda _: "tree",lambda _:self.base)
    def test_identical_squash_tree(self):
        self.assertIn("identical tree",self.decide())
    def test_merged_pr(self):
        self.pr.update(merged_at="time",merge_commit_sha=self.merge)
        self.assertIn("merged PR",self.decide())
    def test_open_pr(self):
        self.assertIsNone(self.decide({"design/test"}))
    def test_protected(self):
        self.branch["protected"]=True
        self.assertIsNone(self.decide())
    def test_main(self):
        self.branch["name"]="main"
        self.pr["head"]["ref"]="main"
        self.assertIsNone(self.decide())
    def test_unknown_prefix(self):
        self.branch["name"]="work"
        self.pr["head"]["ref"]="work"
        self.assertIsNone(self.decide())
    def test_head_changed(self):
        self.branch["commit"]["sha"]="d"*40
        self.assertIsNone(self.decide())
    def test_unmerged_different_tree(self):
        self.trees[self.merge]=("different",self.base)
        self.assertIsNone(self.decide())
    def test_wrong_parent(self):
        self.trees[self.merge]=("tree","e"*40)
        self.assertIsNone(self.decide())
    def test_fork(self):
        self.pr["head"]["repo"]["full_name"]="other/repo"
        self.assertIsNone(self.decide())
    def test_explicit_superseded_branch(self):
        successor={"number":18,"state":"closed","merged_at":"time","merge_commit_sha":self.merge,
                   "head":{"ref":"feature/new","sha":"d"*40,"repo":{"full_name":m.REPO}},
                   "base":{"ref":"main","repo":{"full_name":m.REPO}}}
        with patch.object(m,"SUPERSEDED",{9:("design/test",self.sha,18)}):
            def decide(opened=set(),quality=True,tree="tree"):
                return m.superseded_branch(self.branch,self.pr,opened,self.trees,[successor],
                                           lambda _:tree,lambda _:quality)
            self.assertIn("verified PR #18",decide())
            self.assertIsNone(decide({"design/test"}))
            self.assertIsNone(decide(quality=False))
            self.assertIsNone(decide(tree="different"))
            successor["merged_at"]=None
            self.assertIsNone(decide())
            successor["merged_at"]="time"
            self.branch["commit"]["sha"]="e"*40
            self.assertIsNone(decide())
    def test_owner_cancelled_exact_head(self):
        with patch.object(m,"CANCELLED_HEADS",{9:self.sha}):
            def decide(opened=set()):
                return m.cancelled_branch(self.branch,self.pr,opened)
            self.assertIn("owner cancelled PR #9",decide())
            self.assertIsNone(decide({"design/test"}))
            self.branch["protected"]=True
            self.assertIsNone(decide())
            self.branch["protected"]=False
            self.branch["commit"]["sha"]="e"*40
            self.assertIsNone(decide())
            self.branch["commit"]["sha"]=self.sha
            self.pr["head"]["repo"]["full_name"]="other/repo"
            self.assertIsNone(decide())
            self.pr["head"]["repo"]["full_name"]=m.REPO
            self.pr["state"]="open"
            self.assertIsNone(decide())
            self.pr["state"]="closed"
            self.pr["merged_at"]="time"
            self.assertIsNone(decide())
            self.pr["merged_at"]=None
            self.pr["number"]=99
            self.assertIsNone(decide())

    def test_verified_commit_tree(self):
        tree_sha="f"*40
        with patch.object(m,"api",return_value={"sha":self.sha,"tree":{"sha":tree_sha}}) as get:
            self.assertEqual(m.verified_commit_tree(self.sha),tree_sha)
            get.assert_called_once_with("git/commits/"+self.sha)
        with patch.object(m,"api",return_value={"sha":self.base,"tree":{"sha":tree_sha}}):
            with self.assertRaises(RuntimeError):
                m.verified_commit_tree(self.sha)
        with patch.object(m,"api",return_value={"sha":self.sha,"tree":{"sha":"bad"}}):
            with self.assertRaises(RuntimeError):
                m.verified_commit_tree(self.sha)
        with self.assertRaises(RuntimeError):
            m.verified_commit_tree("main")
    def test_tag_states(self):
        ref="refs/tags/v0.0.12"
        self.assertEqual(m.tag_status({}, "0.0.12",self.sha),"missing")
        self.assertEqual(m.tag_status({ref:self.sha}, "0.0.12",self.sha),"ok")
        self.assertEqual(m.tag_status({ref:self.merge,ref+"^{}":self.sha}, "0.0.12",self.sha),"ok")
        self.assertEqual(m.tag_status({ref:self.merge}, "0.0.12",self.sha),"conflict")
    def test_historical_ref_create_only(self):
        ref = "refs/tags/v0.0.93"
        reply = MagicMock()
        reply.status = 201
        reply.read.return_value = json.dumps({
            "ref": ref, "object": {"type": "commit", "sha": self.sha}})
        with patch.dict(m.os.environ, {"GH_TOKEN": "fixture"}), \
                patch.object(m, "current_tags", side_effect=[{}, {ref: self.sha}]), \
                patch.object(m, "urlopen") as post:
            post.return_value.__enter__.return_value = reply
            m.create_historical_ref("0.0.93", self.sha)
            post.assert_called_once()
            request = post.call_args.args[0]
            self.assertEqual(request.get_method(), "POST")
            self.assertEqual(request.full_url, "https://api.github.com/repos/" + m.REPO + "/git/refs")
            self.assertEqual(json.loads(request.data), {"ref": ref, "sha": self.sha})

    def test_historical_ref_existing_and_conflicting(self):
        ref = "refs/tags/v0.0.93"
        with patch.object(m, "urlopen") as post:
            with patch.object(m, "current_tags", return_value={ref: self.sha}):
                m.create_historical_ref("0.0.93", self.sha)
            with patch.object(m, "current_tags", return_value={ref: self.merge}):
                with self.assertRaisesRegex(RuntimeError, "conflict"):
                    m.create_historical_ref("0.0.93", self.sha)
            with self.assertRaises(ValueError):
                m.create_historical_ref("main", self.sha)
            post.assert_not_called()

    def test_historical_ref_permission_rejection_no_retry(self):
        ref = "refs/tags/v0.0.93"
        denial = HTTPError("https://api.github.com", 403, "Forbidden", {}, io.BytesIO(b""))
        with patch.dict(m.os.environ, {"GH_TOKEN": "fixture"}), \
                patch.object(m, "current_tags", return_value={}), \
                patch.object(m, "urlopen", side_effect=denial) as post, \
                patch.object(m, "push") as push:
            with self.assertRaises(HTTPError):
                m.create_historical_ref("0.0.93", self.sha)
            post.assert_called_once()
            push.assert_not_called()
        # A lost response is accepted only if an exact ref is observed.
        with patch.dict(m.os.environ, {"GH_TOKEN": "fixture"}), \
                patch.object(m, "current_tags", side_effect=[{}, {ref: self.sha}]), \
                patch.object(m, "urlopen", side_effect=URLError("lost")) as post:
            m.create_historical_ref("0.0.93", self.sha)
            post.assert_called_once()

    def test_historical_ref_wrong_response(self):
        ref = "refs/tags/v0.0.93"
        reply = MagicMock()
        reply.status = 201
        reply.read.return_value = json.dumps({
            "ref": ref, "object": {"type": "commit", "sha": self.merge}})
        with patch.dict(m.os.environ, {"GH_TOKEN": "fixture"}), \
                patch.object(m, "current_tags", return_value={}), \
                patch.object(m, "urlopen") as post:
            post.return_value.__enter__.return_value = reply
            with self.assertRaisesRegex(RuntimeError, "Unexpected create-ref response"):
                m.create_historical_ref("0.0.93", self.sha)
            post.assert_called_once()

    def test_version_tag_transport_selection(self):
        ref = "refs/tags/v0.0.93"
        with patch.object(m, "current_tags", side_effect=[{}, {ref: self.sha}]), \
                patch.object(m, "create_historical_ref") as historical, \
                patch.object(m, "push") as push:
            m.create_version_tag("0.0.93", self.sha, self.merge)
            historical.assert_called_once_with("0.0.93", self.sha)
            push.assert_not_called()
        with patch.object(m, "current_tags", side_effect=[{}, {ref: self.sha}]), \
                patch.object(m, "create_historical_ref") as historical, \
                patch.object(m, "push") as push:
            m.create_version_tag("0.0.93", self.sha, self.sha)
            historical.assert_not_called()
            push.assert_called_once_with("origin", self.sha + ":" + ref)

    def test_known_denial_blocks_only_exact_missing_tag(self):
        (version, commit), reason = next(iter(m.BLOCKED_TAG_WRITES.items()))
        plan = {version: commit, "0.0.98": self.sha}
        with patch.object(m, "quality_passed", return_value=True) as quality, \
                patch.object(m, "create_version_tag") as create:
            lines, errors = m.process_version_tags(plan, {}, self.sha, True)
            self.assertEqual(len(errors), 1)
            self.assertIn(f"BLOCKED tag v{version} -> {commit}", errors[0])
            self.assertIn(reason, errors[0])
            self.assertEqual(lines, ["VERIFIED tag v0.0.98 -> " + self.sha])
            quality.assert_called_once_with(self.sha)
            create.assert_called_once_with("0.0.98", self.sha, self.sha)

    def test_known_denial_accepts_observed_tag_but_not_conflict(self):
        (version, commit), _ = next(iter(m.BLOCKED_TAG_WRITES.items()))
        ref = "refs/tags/v" + version
        with patch.object(m, "quality_passed") as quality, \
                patch.object(m, "create_version_tag") as create:
            for refs in ({ref: commit}, {ref: self.base, ref + "^{}": commit}):
                self.assertEqual(m.process_version_tags({version: commit}, refs, self.sha, True),
                                 (["OK tag v" + version], []))
            lines, errors = m.process_version_tags({version: commit}, {ref: self.base}, self.sha, True)
            self.assertEqual(lines, [])
            self.assertEqual(errors, [f"CONFLICT tag v{version}; existing ref untouched"])
            quality.assert_not_called()
            create.assert_not_called()

    def test_known_denial_dry_run_and_direct_guard(self):
        (version, commit), _ = next(iter(m.BLOCKED_TAG_WRITES.items()))
        with patch.object(m, "quality_passed", return_value=True), \
                patch.object(m, "create_version_tag") as create:
            lines, errors = m.process_version_tags({version: commit}, {}, self.sha, False)
            self.assertEqual(lines, [])
            self.assertIn("BLOCKED", errors[0])
            create.assert_not_called()
        with patch.object(m, "current_tags", return_value={}), \
                patch.object(m, "push") as push, \
                patch.object(m, "create_historical_ref") as historical:
            with self.assertRaisesRegex(RuntimeError, "write blocked"):
                m.create_version_tag(version, commit, self.sha)
            push.assert_not_called()
            historical.assert_not_called()

    def test_other_version_or_commit_not_suppressed(self):
        (version, commit), _ = next(iter(m.BLOCKED_TAG_WRITES.items()))
        with patch.object(m, "quality_passed", return_value=True), \
                patch.object(m, "create_version_tag") as create:
            lines, errors = m.process_version_tags({version: self.sha, "0.0.98": commit},
                                                   {}, self.sha, True)
            self.assertEqual(errors, [])
            self.assertEqual(len(lines), 2)
            self.assertEqual([call.args for call in create.call_args_list],
                             [(version, self.sha, self.sha), ("0.0.98", commit, self.sha)])

    def test_version_plan(self):
        chain=[self.sha,*reversed(list(m.HISTORICAL.values()))]
        versions={sha:v for v,sha in m.HISTORICAL.items()}
        versions[self.sha]="0.0.13"
        root=m.HISTORICAL["0.0.0"]
        del versions[root]
        subject=lambda c: "v0.0.0 — Initial" if c==root else "v0.0.13 — Maintenance"
        self.assertEqual(m.tag_plan(chain,versions.__getitem__,subject)["0.0.13"],self.sha)
        with self.assertRaises(RuntimeError):
            m.tag_plan(chain,versions.__getitem__,lambda _: "wrong subject")
    def test_exact_subject_exception(self):
        chain=[self.sha,*reversed(list(m.HISTORICAL.values()))]
        versions={sha:v for v,sha in m.HISTORICAL.items() if v!="0.0.0"}
        versions[self.sha]="0.0.13"
        root=m.HISTORICAL["0.0.0"]
        subject=lambda c: "v0.0.0 — Initial" if c==root else "0.0.13 — Maintenance"
        with patch.object(m,"SUBJECT_EXCEPTIONS",{"0.0.13":(self.sha,"0.0.13 — Maintenance")}):
            self.assertEqual(m.tag_plan(chain,versions.__getitem__,subject)["0.0.13"],self.sha)
            with self.assertRaises(RuntimeError):
                m.tag_plan(chain,versions.__getitem__,lambda c: "v0.0.0 — Initial" if c==root else "0.0.13 — Other")
        with self.assertRaises(RuntimeError):
            m.tag_plan(chain,versions.__getitem__,subject)
        self.assertEqual(m.SUBJECT_EXCEPTIONS["0.0.31"],("87e8a40987c3fd4767c38c0df57c3d63f715e2d8","0.0.31 — Уточнил блокчейн и токены цифрового рубля"))
    def test_root_must_be_exact_initial_commit(self):
        chain=list(reversed(list(m.HISTORICAL.values())))
        versions={sha:v for v,sha in m.HISTORICAL.items() if v!="0.0.0"}
        with self.assertRaises(RuntimeError):
            m.tag_plan(chain+["f"*40],versions.__getitem__,lambda _: "v0.0.0 — Initial")
    def test_later_historical_version_must_match(self):
        chain=list(reversed(list(m.HISTORICAL.values())))
        versions={sha:v for v,sha in m.HISTORICAL.items() if v!="0.0.0"}
        versions[m.HISTORICAL["0.0.1"]]="0.0.99"
        with self.assertRaises(RuntimeError):
            m.tag_plan(chain,versions.__getitem__,lambda _: "v0.0.0 — Initial")
    def test_real_history(self):
        # CI checks real, immutable historical commits too (not only fixtures).
        chain=m.first_parent_chain(m.ANCHOR)
        actual=m.tag_plan(chain,m.ver,lambda c:m.git("show","-s","--format=%s",c))
        self.assertEqual(actual,m.HISTORICAL)
    def test_historical_map_must_match(self):
        with self.assertRaises(RuntimeError):
            m.tag_plan([m.ANCHOR],lambda _: "0.0.12",lambda _: "")

if __name__=="__main__":
    unittest.main()
