Found dispatching nexus-office#618 through the one generator (2026-10-23): a directory claim root that contains a venv explodes the derived claim scope.

Evidence: brief for #618 generated with claim root '_meta/services' against base ~/Developer/Vaults. The derived claim_scope expanded to every file under the root, including _meta/services/tts/.venv/** (thousands of site-packages files). The dispatch-time render of that record produced a 1.8 MB prompt file and was still growing when killed — unusable as a lane prompt. Regenerating with the file root '_meta/services/vaults' produced a clean record (hash af154a876075) and a 4.8 KB render; the lane dispatched on that.

Expected behavior: surface expansion should exclude generated/dependency trees (.venv, venv, node_modules, __pycache__, .git, dist/build outputs) by default, and refuse loudly (rc 2, no file) if a derived claim scope exceeds a sane size instead of emitting a record whose rendering is unusable.

Completion surface: a generator run over a root containing a .venv yields a bounded claim scope with the exclusions visible in derived_from, covered by a test in tests/test_brief_record.py.