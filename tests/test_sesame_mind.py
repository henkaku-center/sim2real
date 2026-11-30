"""Sesame mind skeleton: specs, library, memory, reflexes and ears, without Claude/Jev/robot."""

import array
import io
import json
import math
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import sesame_mind as sm  # noqa: E402
from sim.manifest import load_manifest  # noqa: E402

M = load_manifest()
OSC = {"kind": "osc", "base": "stand", "hz": 1.0, "seconds": 2,
       "joints": [{"joint": "R1", "amp": 20, "offset": 5, "phase": 0.25}]}
KEYS = {"kind": "keys", "base": "rest",
        "keys": [{"ms": 1000, "angles": [{"joint": "L1", "deg": 40}]}, {"ms": 1000, "angles": []}]}


def stand_fw():
    return [M.raw["poses"]["stand"][j.name] for j in M.joints]


def test_osc_frames_follow_the_sine_around_the_base():
    poses = list(sm.frames(M, OSC, hz=4, intensity=1.0))
    assert len(poses) == 9  # 2 s at 4 Hz, both ends
    r1 = [j.name for j in M.joints].index("R1")
    j = M.joint("R1")
    for i, p in enumerate(poses):
        q = math.radians(5 + 20 * math.sin(2 * math.pi * (i / 4 + 0.25)))
        want = M.to_firmware(j, M.pose_internal("stand")["R1"] + q)
        assert p[r1] == pytest.approx(min(max(want, j.limits_deg[0]), j.limits_deg[1]), abs=0.051)
    others = [k for k in range(8) if k != r1]
    assert all([p[k] for k in others] == [stand_fw()[k] for k in others] for p in poses)


def test_frames_clamp_to_manifest_soft_limits():
    wild = {"kind": "osc", "base": "rest", "hz": 1, "seconds": 1,
            "joints": [{"joint": j.name, "amp": 300, "offset": 0, "phase": 0} for j in M.joints]}
    for p in sm.frames(M, wild, intensity=1.0):
        for deg, j in zip(p, M.joints):
            assert j.limits_deg[0] <= deg <= j.limits_deg[1]


def test_keys_interpolate_then_return_and_intensity_scales():
    assert sm.duration(KEYS) == 2.0
    full = sm.angles(M, KEYS, 0.5)
    assert full["L1"] == pytest.approx(20)  # halfway to 40
    assert sm.angles(M, KEYS, 1.0)["L1"] == pytest.approx(40)
    assert sm.angles(M, KEYS, 1.5)["L1"] == pytest.approx(20)  # back toward base
    assert sm.angles(M, KEYS, 0.5, scale=0.5)["L1"] == pytest.approx(10)
    assert sm.angles(M, KEYS, 5.0) == {}


def test_validate_rejects_bad_specs():
    sm.validate(M, OSC)
    sm.validate(M, KEYS)
    for bad in ({**OSC, "joints": [{"joint": "Z9", "amp": 1}]}, {**OSC, "base": "moon"},
                {**OSC, "seconds": 60}, {"kind": "dance"}):
        with pytest.raises(ValueError):
            sm.validate(M, bad)


def test_designer_examples_play_readable_joint_targets_and_return_to_stand():
    for name, mirror, _, why in sm.DESIGN_EXAMPLES:
        design = sm.stock_design_example(M, name, why, mirror)
        spec = sm.spec_of(design)[2]
        sm.validate(M, spec)
        assert spec["kind"] == "keys"
        assert sm.duration(spec) <= 10
        assert all(100 <= k["ms"] <= 2000 for k in spec["keys"])
        poses = list(sm.frames(M, spec, intensity=1))
        assert poses[-1] == pytest.approx(stand_fw(), abs=0.1)
    bow = sm.spec_of(sm.stock_design_example(M, "bow", "test"))[2]
    # At 0.45 s the first 100 ms transition + 200 ms hold and the
    # second 100 ms transition have completed: the full bow silhouette.
    pose = list(sm.frames(M, bow, hz=20, intensity=1))[9]
    expected = {"L1": 0, "R1": 180, "L3": 0, "R3": 180,
                "L2": 180, "R2": 0, "R4": 0, "L4": 180}
    assert dict(zip((j.name for j in M.joints), pose)) == pytest.approx(expected, abs=0.1)


def test_stand_is_a_direct_request_without_matching_understand():
    lib = sm.Library()
    assert sm.stock_request("Sesame, stand.", lib) == "stand"
    assert sm.stock_request("セサミ、立って", lib) == "stand"
    assert sm.stock_request("I understand", lib) is None
    assert sm.stock_request("Do not stand", lib) is None
    assert sm.stock_request("立たないで", lib) is None


def test_library_seeds_firmware_motions_and_persists_learned(tmp_path):
    path = tmp_path / "library.json"
    lib = sm.Library(path)
    assert "wave" in lib.names() and lib.items["wave"]["spec"] == {"kind": "firmware", "name": "wave"}
    lib.add("wiggle", "くねくね", OSC)
    assert set(json.loads(path.read_text())) == {"wiggle"}  # built-ins are not written
    assert sm.Library(path).items["wiggle"]["spec"] == OSC


def test_memory_roundtrip_and_notes(tmp_path):
    mem = sm.Memory(tmp_path)
    mem.add({"t": 1, "text": "a"})
    mem.add({"t": 2, "text": "b"})
    mem.notes = "- 手を振るのが好き"
    again = sm.Memory(tmp_path)
    assert [e["text"] for e in again.recent(1)] == ["b"]
    assert again.notes == "- 手を振るのが好き"
    assert sm.Memory().notes == ""


def test_rule_reflex():
    lib, r = sm.Library(), sm.RuleReflex()
    assert r.decide(sm.Moment("chat", "walk_backward して"), lib).action == "walk_backward"
    assert r.decide(sm.Moment("chat", "猫みたいな動きを作って"), lib).action == sm.NEW
    assert r.decide(sm.Moment("radio", "作って"), lib).action == sm.NONE  # only chat invents
    assert r.decide(sm.Moment("sound", loudness=4000, onset=True), lib).action == "shake"


def test_jev_request_and_tolerant_parse():
    lib = sm.Library()
    body = sm.jev_request(sm.Moment("voice", "こんにちは", 900.0), lib, "notes")
    qs = body["questions"]
    assert body["model"] == "jev-latest" and json.loads(body["state"])["heard"] == "こんにちは"
    assert qs["action"]["options"][-2:] == [sm.NEW, sm.NONE] and len(qs["action"]["options"]) <= 255
    assert qs["intensity"]["criteria"] == list(sm.INTENSITY)
    opts = qs["action"]["options"]
    d = sm.jev_decision({"answers": {"action": {"answer": "wave", "confidence": 0.9},
                                     "intensity": {"score": 1.5}, "addressed": {"probability": 0.8}}}, opts)
    assert (d.action, d.intensity, d.addressed, d.confidence) == ("wave", 0.5, 0.8, 0.9)
    d = sm.jev_decision({"action": {"selected": "moonwalk"}}, opts)
    assert (d.action, d.intensity, d.addressed) == (sm.NONE, 0.5, None)


def test_design_schema_and_spec_of():
    schema = sm.design_schema(M)
    assert schema["properties"]["joints"]["items"]["properties"]["joint"]["enum"] == [j.name for j in M.joints]
    design = {"name": "wiggle", "about": "くねくね", **OSC, "keys": []}
    assert sm.spec_of(design) == ("wiggle", "くねくね", OSC)
    assert sm.spec_of({"name": "n", "about": "a", **KEYS, "hz": 0, "seconds": 0, "joints": []})[2] == KEYS


TROT = {"kind": "axes", "hz": 2, "seconds": 1,
        "axes": [{"axis": "stride", "amp": 15, "offset": 0, "phase": 0},
                 {"axis": "lift", "amp": 10, "offset": 0, "phase": 0.25}]}


def test_axes_frames_are_the_motion_space_trot():
    from sim.motion_space import firmware_pose, gait
    for i, p in enumerate(sm.frames(M, TROT, hz=10, intensity=1.0)):
        want = firmware_pose(gait(i / 10, 2, stride=15, lift=10), M)
        assert p == pytest.approx(want, abs=0.051)


def test_axes_frames_shrink_wild_poses_into_the_motion_space():
    from sim.motion_space import feasible, firmware_pose, load_space, project
    crouch = {"kind": "axes_keys", "keys": [{"ms": 500, "axes": [{"axis": "height", "value": -30},
                                                                  {"axis": "pitch", "value": 20}]}]}
    last = list(sm.frames(M, crouch, hz=10, intensity=1.0))[-1]
    z = project({"height": load_space()["center"]["height"] - 30, "pitch": 20})
    assert feasible(z) and -8 < z["height"] - 42 < 0 and 0 < z["pitch"] < 20
    assert last == pytest.approx(firmware_pose(z, M), abs=0.051)


def test_axes_specs_validate_and_round_trip_the_schema():
    sm.validate(M, TROT)
    with pytest.raises(ValueError, match="axes"):
        sm.validate(M, {**TROT, "axes": [{"axis": "R1", "amp": 1}]})
    schema = sm.design_schema(M)
    assert schema["properties"]["axes"]["items"]["properties"]["axis"]["enum"] == list(sm.AXES)
    design = {"name": "trot", "about": "とことこ", **TROT, "base": "stand", "joints": [],
              "keys": [{"ms": 100, "axes": [], "angles": []}]}
    assert sm.spec_of(design) == ("trot", "とことこ", TROT)
    keyed = {"name": "bow", "about": "おじぎ", "kind": "axes_keys", "base": "stand", "hz": 0, "seconds": 0,
             "axes": [], "joints": [], "keys": [{"ms": 400, "axes": [{"axis": "pitch", "value": -4}], "angles": []}]}
    assert sm.spec_of(keyed)[2] == {"kind": "axes_keys", "keys": [{"ms": 400, "axes": [{"axis": "pitch", "value": -4}]}]}
    assert "stride" in sm.DESIGN_SYSTEM and "axes_keys" in sm.DESIGN_SYSTEM


class FakeSpine:
    manifest = M
    robot = None

    def __init__(self):
        self.played = []

    def start(self, entry, intensity=0.5, tempo=1.0):
        self.played.append((entry["spec"], intensity))
        self.tempo = tempo


class FakeDesigner:
    def __init__(self, spec=OSC):
        self.spec = spec

    def design(self, moment, library, notes=""):
        return "wiggle", "くねくね", self.spec

    def ruminate(self, recent, notes=""):
        return f"- {len(recent)} things happened"


class BrokenReflex:
    by = "jev"

    def decide(self, *a):
        raise OSError("no route to host")


def test_idle_reflection_waits_for_new_events():
    # Multiple empty intervals must not repeatedly reinterpret the same history.
    # A new input enables another reflection; the manual endpoint is unaffected.
    import queue
    events = iter([queue.Empty, queue.Empty, sm.Moment("chat", "hello"),
                   queue.Empty, queue.Empty, None])
    calls = []

    class Moments:
        def get(self, timeout):
            assert timeout == 300
            event = next(events)
            if event is queue.Empty:
                raise queue.Empty
            return event

    class Mind:
        def ruminate(self):
            calls.append("reflect")

        def handle(self, moment):
            calls.append(moment.text)

    sm.think(Mind(), Moments(), 300)
    assert calls == ["reflect", "hello", "reflect"]


def test_mind_invents_learns_and_replays(tmp_path):
    spine = FakeSpine()
    mind = sm.Mind(sm.RuleReflex(), sm.Library(tmp_path / "lib.json"), sm.Memory(tmp_path), spine,
                   FakeDesigner(), clock=lambda: 7.0)
    entry = mind.handle(sm.Moment("chat", "くねくねする動きを作って"))
    assert entry["did"] == "wiggle" and "new motion" in entry["note"] and entry["t"] == 7.0
    assert spine.played == [(OSC, 0.6)]
    assert mind.handle(sm.Moment("chat", "wiggle もう一回"))["did"] == "wiggle"  # no designer needed now
    mind.ruminate()
    assert mind.memory.notes == "- 2 things happened"


def test_mind_survives_bad_designs_and_reflex_outages(tmp_path):
    spine = FakeSpine()
    mind = sm.Mind(BrokenReflex(), sm.Library(), sm.Memory(), spine, FakeDesigner({"kind": "dance"}))
    assert mind.handle(sm.Moment("chat", "dance"))["by"] == "rules"
    entry = mind.handle(sm.Moment("chat", "新しいのを作って"))
    assert entry["did"] == sm.NONE and "design failed" in entry["note"]
    assert len(spine.played) == 1
    mind.designer.ruminate = lambda *a: (_ for _ in ()).throw(RuntimeError("offline"))
    mind.ruminate()  # logged, not raised
    assert mind.memory.notes == ""


class SlowLLMReflex:
    by = "llm:claude"

    def __init__(self, answers):
        self.answers = iter(answers)

    def decide(self, moment, library, notes=""):
        time.sleep(0.2)
        return sm.Decision(next(self.answers), 0.6, 1.0, by=self.by)


class SlowDesigner(FakeDesigner):
    def __init__(self):
        super().__init__()
        self.calls = 0

    def design(self, moment, library, notes=""):
        self.calls += 1
        time.sleep(0.2)
        return super().design(moment, library, notes)


def test_model_reflex_designs_in_parallel_and_drops_unused_designs(tmp_path):
    from threading import Barrier

    spine, designer = FakeSpine(), SlowDesigner()
    mind = sm.Mind(SlowLLMReflex([sm.NEW, "wave", sm.NEW]), sm.Library(tmp_path / "lib.json"), sm.Memory(tmp_path),
                   spine, designer)
    # Both calls must enter before either may finish. This fails for serial
    # dispatch without making durable disk writes part of a model latency budget.
    together = Barrier(2, timeout=5)
    decide, design = mind.reflex.decide, designer.design
    def concurrent_decide(*args, **kwargs):
        together.wait()
        return decide(*args, **kwargs)
    def concurrent_design(*args, **kwargs):
        together.wait()
        return design(*args, **kwargs)
    mind.reflex.decide, designer.design = concurrent_decide, concurrent_design
    entry = mind.handle(sm.Moment("chat", "くねくねして"))
    assert entry["did"] == "wiggle"
    mind.reflex.decide, designer.design = decide, design
    assert mind.handle(sm.Moment("chat", "こんにちは"))["did"] == "wave" and designer.calls == 2
    assert "wiggle_2" not in mind.library.items  # the early design for "wave" was not kept
    designer.design = lambda *a: (_ for _ in ()).throw(RuntimeError("overloaded"))
    assert "design failed: overloaded" in mind.handle(sm.Moment("chat", "もう一つ"))["note"]
    rules = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(), FakeSpine(), SlowDesigner())
    rules.handle(sm.Moment("chat", "wave"))
    assert rules.designer.calls == 0  # the rules reflex pays for no design


def test_mind_shows_thinking_then_idle_and_cue_rejects_command_chains(tmp_path):
    sent = []

    class Robot:
        def command(self, text):
            sent.append(text)
            return True, "OK FACE"

    spine = FakeSpine()
    spine.robot = Robot()
    mind = sm.Mind(sm.RuleReflex(), sm.Library(tmp_path / "lib.json"), sm.Memory(tmp_path), spine, FakeDesigner())
    mind.handle(sm.Moment("chat", "くねくねする動きを作って"))   # designed motion
    mind.handle(sm.Moment("chat", "wave"))                     # firmware motion sets its own face
    mind.handle(sm.Moment("chat", "ふーん"))                   # nothing to do
    time.sleep(0.1)
    assert sorted(sent) == sorted(["face thinking", "face idle", "face thinking", "face thinking", "face idle"])
    assert mind.cue("surprised") and not mind.cue("happy;off") and not mind.cue("")


def test_remote_ear_state_reaches_latest_and_sets_faces_once(tmp_path):
    sent = []

    class Robot:
        def command(self, text):
            sent.append(text)
            return True, "OK FACE"

    spine = FakeSpine()
    spine.robot = Robot()
    spine.health = "ok"
    mind = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(tmp_path), spine)
    assert json.loads(sm.latest(mind))["ear"] is None
    mind.hear_ear({"s": "listening", "level": 0.4})
    mind.hear_ear({"s": "listening", "level": 7})
    mind.hear_ear({"s": "thinking"})
    ear = mind.hear_ear({"s": "heard", "text": "立って" * 100})
    assert ear["level"] == 0 and len(ear["text"]) == 200
    assert json.loads(sm.latest(mind))["ear"]["s"] == "heard"
    with pytest.raises(ValueError):
        mind.hear_ear({"s": "face happy;off"})
    time.sleep(0.1)
    assert sorted(sent) == ["face surprised", "face thinking"]  # one face per state change
    mind.ear["t"] -= 60
    assert json.loads(sm.latest(mind))["ear"] is None  # stale


def test_spine_dry_run_and_streaming():
    sent = []

    class FakeRobot:
        def command(self, text):
            sent.append(text)
            return True, "OK"

    sm.Spine(M).play({"spec": OSC})  # dry: prints, sends nothing
    assert sm.Spine(M, FakeRobot(), hz=4, sleep=lambda s: None).play({"spec": OSC}) == 0
    assert len(sent) == 10 and sent[-1] == "motion stand"  # stands up again afterwards
    assert all(s.startswith("pose ") and len(s.split()) == 9 for s in sent[:-1])


def tone(level, seconds):
    n = int(sm.RATE * seconds)
    return array.array("h", [int(level * math.sqrt(2) * math.sin(i / 3)) for i in range(n)]).tobytes()


def test_utterances_split_on_silence_and_flag_onsets():
    audio = tone(50, 1.0) + tone(5000, 0.5) + tone(50, 1.0) + tone(1000, 0.3) + tone(50, 1.0)
    events = list(sm.utterances(io.BytesIO(audio)))
    speech = [v for k, v in events if k == "speech"]
    sounds = [v for k, v in events if k == "sound"]
    assert len(speech) == 2
    assert len(speech[0]) >= 0.5 * sm.RATE * 2  # whole loud stretch plus its silent tail
    assert sounds == [pytest.approx(5000, rel=0.05)]  # one per bang; the 1000 RMS voice is not one


def test_chat_server_accepts_posts_from_the_robot_page(tmp_path):
    import queue
    import urllib.request
    moments = queue.Queue()
    mind = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(tmp_path), FakeSpine())
    server = sm.serve(0, mind, moments)
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        req = urllib.request.Request(base + "/say", "wave".encode(), method="POST",
                                     headers={"Origin": "http://sesame-s3-8b2c.local", "Content-Type": "text/plain"})
        with urllib.request.urlopen(req) as r:
            assert r.status == 202 and r.headers["Access-Control-Allow-Origin"] == "*"
        assert moments.get_nowait() == sm.Moment("chat", "wave")
        with urllib.request.urlopen(base + "/log") as r:
            assert r.headers["Access-Control-Allow-Origin"] == "*" and json.loads(r.read()) == []
    finally:
        server.shutdown()


def no_claude_auth(monkeypatch, tmp_path):
    for env in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE", "TYPESAFE_API_KEY"):
        monkeypatch.delenv(env, raising=False)
    monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path / "anthropic"))


def test_settings_validate_persist_and_refuse_keys(tmp_path, monkeypatch):
    no_claude_auth(monkeypatch, tmp_path)
    st = sm.Settings(tmp_path)
    assert st.values["reflex"] == "rules" and st.public()["claude_auth"] == ""
    st.update({"reflex": "jev", "anthropic_key": "sk-secret", "live": 1, "unknown": "x"})
    with pytest.raises(ValueError):
        st.update({"designer": "gpt"})
    again = sm.Settings(tmp_path)
    view = again.public()
    assert view["reflex"] == "jev" and view["live"] is True and "unknown" not in view
    assert "sk-secret" not in (tmp_path / "config.json").read_text()  # keys never arrive over HTTP
    assert (tmp_path / "config.json").stat().st_mode & 0o777 == 0o600


def test_claude_auth_sources(tmp_path, monkeypatch):
    no_claude_auth(monkeypatch, tmp_path)
    assert sm.claude_auth() == ""
    creds = tmp_path / "anthropic" / "credentials"
    creds.mkdir(parents=True)
    (creds / "default.json").write_text("{}")  # what `ant auth login` leaves behind
    assert sm.claude_auth() == "profile"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    assert sm.claude_auth() == "key"


def test_build_reports_missing_keys_and_falls_back(tmp_path, monkeypatch):
    no_claude_auth(monkeypatch, tmp_path)
    st = sm.Settings(tmp_path)
    mind = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(), sm.Spine(M))
    status = mind.configure(st)  # designer claude without a key
    assert status["designer"] == "none" and "ant auth login" in status["error"] and status["reflex"] == "rules"
    st.update({"reflex": "llm", "reflex_brain": "local", "designer": "local", "local_model": "tiny"})
    status = mind.configure(st)
    assert (status["reflex"], status["designer"], status["error"]) == ("llm:local", "local", "")
    st.update({"reflex": "jev", "jev_url": "http://localhost:9/v1/systemone"})
    assert mind.configure(st)["reflex"] == "jev" and mind.reflex.url.startswith("http://localhost:9")


def test_local_brain_and_llm_reflex():
    sent = []

    def post(body):
        sent.append(body)
        return {"choices": [{"message": {"content": 'Sure! {"action": "wave_2", "intensity": -1, "addressed": 0.7}'}}]}

    brain = sm.LocalBrain("http://localhost:8080/v1/", "tiny", post=post)
    lib = sm.Library()
    lib.add("wave", "前足をふりふり", {"kind": "keys", "base": "stand", "keys": [{"ms": 300, "angles": []}]})
    d = sm.LLMReflex(brain).decide(sm.Moment("chat", "手を振って"), lib)
    assert (d.action, d.intensity, d.addressed, d.by) == ("wave_2", 0.0, 0.7, "llm:local")  # stock wave is hidden
    rf = sent[0]["response_format"]["json_schema"]
    assert sent[0]["model"] == "tiny" and rf["schema"]["properties"]["action"]["enum"] == ["wave_2", sm.NEW, sm.NONE]
    sm.LLMReflex(brain, use_stock=True).decide(sm.Moment("chat", "x"), lib)
    assert "dance" in sent[-1]["response_format"]["json_schema"]["schema"]["properties"]["action"]["enum"]
    assert sm.local_models("http://127.0.0.1:9/v1") == []  # nothing listening


def test_config_endpoint_round_trip(tmp_path, monkeypatch):
    import queue
    import urllib.request
    no_claude_auth(monkeypatch, tmp_path)
    mind = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(tmp_path), sm.Spine(M))
    mind.configure(sm.Settings(tmp_path))
    server = sm.serve(0, mind, queue.Queue())
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        body = json.dumps({"designer": "none", "typesafe_key": "ts-secret", "local_url": "http://127.0.0.1:9/v1"})
        with urllib.request.urlopen(urllib.request.Request(base + "/config", body.encode(), method="POST")) as r:
            view = json.loads(r.read())
        assert not view["typesafe_key_set"] and "ts-secret" not in json.dumps(view)
        assert view["status"] == {"reflex": "rules", "designer": "none", "robot": "", "body": "off", "error": ""}
        assert view["local_models"] == []
        with urllib.request.urlopen(base + "/thoughts") as r:
            assert "ウラシマの頭の中" in r.read().decode()
        with urllib.request.urlopen(base + "/trace") as r:
            assert json.loads(r.read()) == []
        bad = urllib.request.Request(base + "/config", b'{"reflex": "psychic"}', method="POST")
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(bad)
        assert e.value.code == 400
        with urllib.request.urlopen(base + "/space") as r:
            assert r.headers["Content-Type"].startswith("text/plain") and "stride" in r.read().decode()
    finally:
        server.shutdown()


# ---------------------------------------------------------------- voice body


def excited_pcm(seconds=1.5):
    """Rising 330 -> 430 Hz syllables as int16 bytes, like the simulator's excited voice."""
    from sim.voice_motion import synth_utterance
    audio = synth_utterance("excited")
    reps = int(seconds * sm.RATE / len(audio)) + 1
    pcm = [int(max(-1, min(1, x)) * 32767) for x in list(audio) * reps]
    return array.array("h", pcm).tobytes()


def quiet_body():
    body = sm.VoiceBody(M, FakeSpine())
    body.started = True  # no loop/sender threads: the test steps frames itself
    return body


def test_voice_body_hears_prosody_and_poses_inside_limits():
    body = quiet_body()
    body.set_mode("both")
    pcm = excited_pcm()
    for i in range(0, len(pcm), 3200):  # 100 ms chunks, as the ears read them
        body.feed(pcm[i:i + 3200])
        while not body.frames.empty():
            target = body.step(body.frames.get())
    state = body.state()
    assert state["arousal"] > 0.5 and state["amp"] > 0.3 and state["f0"] > 300
    for deg, j in zip(body.pose(target), M.joints):
        assert j.limits_deg[0] <= deg <= j.limits_deg[1]
    assert body.pose(body.cpg.base) == [float(x) for x in stand_fw()]


def test_voice_body_off_ignores_audio_and_words():
    body = quiet_body()
    body.feed(excited_pcm(0.3))
    assert body.frames.empty() and body.hear_words("落ち着いて") == "-"


def test_mind_routes_words_to_the_body_and_skips_the_spine(tmp_path):
    spine = FakeSpine()
    mind = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(tmp_path), spine)
    mind.body.started = True
    settings = sm.Settings(tmp_path)
    settings.update({"body": "words"})
    mind.configure(settings)
    assert mind.handle(sm.Moment("chat", "おいで")) ["did"] == "body:approach"
    assert mind.handle(sm.Moment("chat", "こんにちは"))["did"] == "body:-"
    assert mind.handle(sm.Moment("sound", loudness=5000, onset=True)) is None
    assert spine.played == [] and mind.body.state()["intent"] == "-"  # no step yet
    mind.body.step(sm.VoiceBody.SILENCE)
    assert mind.body.state()["intent"] == "approach"
    with pytest.raises(ValueError):
        settings.update({"body": "dance"})
    settings.update({"body": "off"})
    mind.configure(settings)
    mind.handle(sm.Moment("chat", "wave"))
    assert spine.played  # back to the reflex and library


def test_body_endpoint(tmp_path):
    import queue
    import urllib.request
    mind = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(tmp_path), sm.Spine(M))
    mind.configure(sm.Settings(tmp_path))
    server = sm.serve(0, mind, queue.Queue())
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{server.server_address[1]}/body") as r:
            assert r.headers["Access-Control-Allow-Origin"] == "*"
            state = json.loads(r.read())
        assert state["mode"] == "off" and state["mic"] is False and state["f0"] is None
    finally:
        server.shutdown()


def test_body_drives_the_simulated_robot(tmp_path):
    import time
    mind = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(tmp_path), sm.Spine(M))
    settings = sm.Settings(tmp_path)
    settings.update({"host": "sim", "live": True, "body": "words"})
    mind.configure(settings)
    try:
        robot = mind.spine.robot
        assert robot is sm.sim_robot() and robot.host == "sim"
        mind.handle(sm.Moment("chat", "あそぼう"))  # play: a lively trot
        deadline = time.monotonic() + 5
        while mind.body.sent < 10 and time.monotonic() < deadline:
            time.sleep(0.1)
        state = mind.body.state()
        assert state["robot"] == "sim" and state["intent"] == "play" and state["sent"] >= 10, state
        assert robot.mode == "run" and not state["error"]
        assert 'id=body' in sm.PAGE and "sim.mjpg" in sm.PAGE
    finally:
        settings.update({"body": "off", "live": False})
        mind.configure(settings)
        mind.link and mind.link.set()


def test_announce_tells_the_robot_where_the_mind_is(tmp_path):
    import threading
    sent = []

    class Robot:
        def __init__(self, host):
            self.host = host

        def get(self, path):
            return True, "mode=0 outputs=0 mind=" + (sent[-1].split()[1] if sent else "-") + "\n"

        def command(self, text):
            sent.append(text)
            return True, "OK MIND " + text.split()[1]

    mind = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(tmp_path), FakeSpine())
    mind.configure(sm.Settings(tmp_path))
    assert sm.lan_url("127.0.0.1", 8765) == "http://127.0.0.1:8765"
    stop = threading.Event()
    stop.set()  # one round
    sm.announce(mind, ["127.0.0.1"], 8765, stop=stop, robot_of=Robot)
    sm.announce(mind, ["127.0.0.1"], 8765, stop=stop, robot_of=Robot)  # already told: nothing new
    assert sent == ["mind http://127.0.0.1:8765"]


def test_mic_on_demand_opens_only_while_the_body_listens(monkeypatch):
    import argparse
    import queue
    import threading
    import time
    starts, fed = [], []
    silence = [sys.executable, "-c", "import sys,time\nwhile True: sys.stdout.buffer.write(bytes(3200)); "
               "sys.stdout.flush(); time.sleep(0.05)"]
    monkeypatch.setattr(sm, "source_command", lambda args: starts.append(1) or silence)

    class Body:
        mode = "off"

        def feed(self, data):
            fed.append(len(data))

    body = Body()
    args = argparse.Namespace(sdr=None, mic=True, mic_on_demand=True, whisper_model=None, silence_rms=300.0)
    threading.Thread(target=sm.hear, args=(args, queue.Queue(), body, 0.02), daemon=True).start()
    time.sleep(0.3)
    assert starts == [] and fed == []  # body off: the microphone stays closed
    body.mode = "prosody"
    deadline = time.monotonic() + 5
    while not fed and time.monotonic() < deadline:
        time.sleep(0.02)
    assert starts == [1] and fed
    body.mode = "off"
    time.sleep(0.5)
    n = len(fed)
    time.sleep(0.3)
    assert len(fed) == n and starts == [1]  # closed again, not restarted


def test_robot_caches_the_mdns_address_and_looks_again_after_a_failure(monkeypatch):
    import urllib.request
    from sesame_remote import Robot
    looked, opened = [], []

    class Reply:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b"OK"

    def urlopen(url, timeout):
        opened.append(url)
        if len(opened) == 3:
            raise OSError("no route")
        return Reply()

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(sm.time, "sleep", lambda s: None)
    robot = Robot("sesame-s3-test.local", resolve=lambda name: looked.append(name) or f"10.0.0.{len(looked)}")
    assert robot.get("/status") == (True, "OK") and robot.command("stop")[0]
    assert looked == ["sesame-s3-test.local"] and opened[1].startswith("http://10.0.0.1/cmd")
    assert robot.get("/status") == (True, "OK")  # third open fails, the name is looked up again
    assert len(looked) == 2 and opened[-1] == "http://10.0.0.2/status"
    assert robot.base == "http://sesame-s3-test.local"


def test_console_keeps_printed_lines_for_the_pages():
    out = io.StringIO()
    console = sm.Console(keep=3)
    tee = console.tee(out)
    print("> motion dance", file=tee)
    tee.write("OK MOT")
    tee.write("ION dance\n\n  (spine) no link\nhalf")
    assert out.getvalue().startswith("> motion dance\nOK MOTION dance")  # still reaches the terminal/log
    assert [line for _, line in console.recent()] == ["> motion dance", "OK MOTION dance", "  (spine) no link"]
    print("next", file=tee)
    assert [line for _, line in console.recent(2)] == ["  (spine) no link", "halfnext"]  # a partial line waits
    assert tee.encoding == out.encoding


def test_ease_shapes_a_key_and_tempo_rescales_time():
    eased = {"kind": "keys", "base": "stand", "keys": [{"ms": 1000, "ease": "in", "angles": [{"joint": "L1", "deg": 40}]},
                                                       {"ms": 1000, "ease": "out", "angles": []}]}
    sm.validate(M, eased)
    assert sm.angles(M, KEYS, 0.5)["L1"] == pytest.approx(20)  # linear: halfway at half time
    assert sm.angles(M, eased, 0.5)["L1"] == pytest.approx(10)  # in: a quarter of the way (wind-up)
    assert sm.angles(M, eased, 1.5)["L1"] == pytest.approx(10)  # out: already 3/4 of the way back
    with pytest.raises(ValueError):
        sm.validate(M, {**eased, "keys": [{"ms": 500, "ease": "bounce", "angles": []}]})
    normal = list(sm.frames(M, eased, hz=20, intensity=1.0))
    fast = list(sm.frames(M, eased, hz=20, intensity=1.0, tempo=2.0))
    slow = list(sm.frames(M, eased, hz=20, intensity=1.0, tempo=0.1))  # clamped to 0.5
    assert (len(normal), len(fast), len(slow)) == (41, 21, 81)
    assert fast[10] == normal[20] and slow[80] == normal[40]
    design = {"name": "flick", "about": "ため", "kind": "keys", "base": "stand", "hz": 0, "seconds": 0,
              "axes": [], "joints": [], "keys": [{"ms": 800, "ease": "in", "axes": [], "angles": []},
                                                 {"ms": 200, "ease": "linear", "axes": [], "angles": []}]}
    assert [k.get("ease") for k in sm.spec_of(design)[2]["keys"]] == ["in", None]
    assert sm.design_schema(M)["properties"]["keys"]["items"]["properties"]["ease"]["enum"] == list(sm.EASE)


def test_speed_words_set_the_tempo():
    lib = sm.Library()
    assert sm.RuleReflex().decide(sm.Moment("chat", "速く dance"), lib).tempo == 1.5
    assert sm.RuleReflex().decide(sm.Moment("chat", "ゆっくり wave"), lib).tempo == 0.6
    assert sm.RuleReflex().decide(sm.Moment("chat", "dance"), lib).tempo == 1.0


def test_trace_shows_reasoning_design_and_curve(tmp_path):
    class Brainy:
        by = "fake"

        def decide(self, moment, library, notes=""):
            return sm.Decision(sm.NEW, 1.0, 0.9, by="fake", tempo=2.0, why="まだ無い動き", considered=3)

    class Designer:
        by = "fake"

        def design(self, moment, library, notes=""):
            return ("flick", "ため", {"kind": "axes_keys", "keys": [
                {"ms": 800, "ease": "in", "axes": [{"axis": "height", "value": -6}]},
                {"ms": 200, "axes": [{"axis": "height", "value": 4}, {"axis": "pitch", "value": 2}]}]}, "溜めて弾く")

    mind = sm.Mind(Brainy(), sm.Library(), sm.Memory(tmp_path), FakeSpine(), Designer())
    mind.handle(sm.Moment("chat", "寒いね"))
    [e] = sm.trace(mind)
    assert (e["why"], e["considered"], e["design"]["why"], e["did"]) == ("まだ無い動き", 3, "溜めて弾く", "flick")
    c = e["motion"]["curve"]
    assert list(c["series"]) == ["height", "pitch"] and c["unit"] == "axis"
    assert c["keys"] == [{"t": 0.4, "ease": "in"}, {"t": 0.5, "ease": "linear"}]  # tempo 2 halves time
    assert len(c["t"]) == 21 and c["series"]["height"][-1] == pytest.approx(4)
    assert sm.curve(M, {"kind": "firmware", "name": "dance"}) is None


def test_a_reset_robot_is_armed_again():
    class Robot:
        def __init__(self):
            self.armed, self.sent = False, []

        def command(self, text):
            self.sent.append(text)
            if text == "arm run":
                self.armed = True
                return True, "OK ARMED"
            return (True, "OK") if self.armed else (False, "ERR arm run first")

    robot, t = Robot(), [0.0]
    clock = lambda: t[0]  # noqa: E731
    assert sm.armed_command(robot, "pose 90 90 90 90 90 90 90 90", clock) == (True, "OK")
    assert robot.sent == ["pose 90 90 90 90 90 90 90 90", "arm run", "pose 90 90 90 90 90 90 90 90"]
    assert sm.armed_command(robot, "stop", clock) == (True, "OK") and robot.sent[-1] == "stop" and len(robot.sent) == 4
    robot.armed, t[0] = False, 5.0  # reset again while moving: a sagging battery
    assert sm.armed_command(robot, "pose 1", clock) == (False, "ERR robot keeps resetting (battery low?)")
    assert robot.sent[-1] == "pose 1" and "arm run" not in robot.sent[4:]
    t[0] = 40.0  # quiet for the window: try again
    assert sm.armed_command(robot, "pose 2", clock) == (True, "OK") and robot.sent[-2:] == ["arm run", "pose 2"]


def test_guest_port_only_talks_and_shows_thoughts(tmp_path):
    import queue
    import urllib.error
    import urllib.request
    mind = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(tmp_path), sm.Spine(M))
    moments, t = queue.Queue(), [100.0]
    server = sm.serve_guest(0, mind, moments, sm.Gate(every=4.0, clock=lambda: t[0]))
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def post(path, body):
        return urllib.request.urlopen(urllib.request.Request(base + path, body.encode(), method="POST"))

    try:
        with urllib.request.urlopen(base + "/") as r:
            assert "話しかける" in r.read().decode() and r.headers["Cache-Control"] == "no-store"
        r = post("/say", "こんにちは")
        assert r.status == 202 and moments.get_nowait().text == "こんにちは"
        assert abs(json.loads(r.read())["t"] - time.time()) < 5  # the page matches its card by this
        with pytest.raises(urllib.error.HTTPError) as e:
            post("/say", "もう一回")  # within 4 s
        assert e.value.code == 429 and json.loads(e.value.read())["wait_s"] == 4.0
        t[0] += 4.0
        assert post("/say", "あ" * 500).status == 202 and len(moments.get_nowait().text) == 200
        for path, body in (("/config", '{"live": true}'), ("/ruminate", ""), ("/ear", '{"s": "heard"}'), ("/cue", "x")):
            with pytest.raises(urllib.error.HTTPError) as e:
                post(path, body)
            assert e.value.code == 404  # settings stay on the admin port
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(base + "/config")
        with urllib.request.urlopen(base + "/latest") as r:
            assert json.loads(r.read()) == {"n": 0, "t": 0, "robot": "dry", "doing": "", "ear": None, "alone": False, "alone_playing": False}
        mind.memory.add({"t": 5.0, "text": "x" * 4000, "did": "none"})
        with urllib.request.urlopen(base + "/latest") as r:
            assert json.loads(r.read()) == {"n": 1, "t": 5.0, "robot": "dry", "doing": "none", "ear": None, "alone": False, "alone_playing": False}
        import gzip
        req = urllib.request.Request(base + "/trace", headers={"Accept-Encoding": "gzip"})
        with urllib.request.urlopen(req) as r:
            assert r.headers["Content-Encoding"] == "gzip"
            assert json.loads(gzip.decompress(r.read()))[0]["text"] == "x" * 4000
    finally:
        server.shutdown()


def test_gate_spaces_messages_and_stops_for_the_day():
    t, day = [0.0], ["2026-11-26"]
    gate = sm.Gate(every=4.0, daily=2, clock=lambda: t[0], today=lambda: day[0])
    assert gate.wait_s() == 0 and gate.wait_s() == 4.0
    t[0] = 4.0
    assert gate.wait_s() == 0
    t[0] = 100.0
    assert gate.wait_s() == math.inf  # two used today
    day[0] = "2026-11-27"
    assert gate.wait_s() == 0


def test_designed_motions_stand_up_after_and_the_stand_button(tmp_path):
    class Robot:
        sent = []

        def command(self, text):
            self.sent.append(text)
            return True, "OK"

    robot = Robot()
    spine = sm.Spine(M, robot, hz=10, sleep=lambda s: None)
    spine.play({"spec": {"kind": "axes_keys", "keys": [{"ms": 300, "axes": [{"axis": "height", "value": -4}]}]}})
    assert robot.sent[0].startswith("pose ") and robot.sent[-1] == "motion stand"
    assert spine.health == "ok"
    mind = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(tmp_path), FakeSpine())
    e = mind.stand()
    assert (e["did"], e["source"]) == ("stand", "button") and mind.spine.played[-1][0]["name"] == "stand"
    assert sm.trace(mind)[-1]["motion"]["kind"] == "firmware"


def test_pads_list_learned_first_and_play_at_once(tmp_path):
    import queue
    import urllib.error
    import urllib.request
    lib = sm.Library()
    lib.add("hop", "ぴょん", {"kind": "axes_keys", "keys": [{"ms": 300, "axes": [{"axis": "height", "value": 3}]}]})
    lib.add("sway", "ゆらゆら", {"kind": "axes_keys", "keys": [{"ms": 300, "axes": [{"axis": "roll", "value": 2}]}]})
    mind = sm.Mind(sm.RuleReflex(), lib, sm.Memory(tmp_path), FakeSpine())
    server = sm.serve_guest(0, mind, queue.Queue())
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urllib.request.urlopen(base + "/motions") as r:
            pads = json.loads(r.read())
        assert [p["name"] for p in pads[:3]] == ["sway", "hop", "rest"] and pads[2]["stock"]
        body = json.dumps({"name": "hop", "tempo": 5, "intensity": 0.9}).encode()
        assert urllib.request.urlopen(urllib.request.Request(base + "/play", body, method="POST")).status == 202
        assert mind.spine.played[-1][0]["keys"][0]["axes"][0]["axis"] == "height" and mind.spine.tempo == 2.0
        e = sm.trace(mind)[-1]
        assert (e["source"], e["did"], e["tempo"], e["intensity"]) == ("pad", "hop", 2.0, 0.9)
        import time
        time.sleep(0.45)
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(urllib.request.Request(base + "/play", b'{"name": "nope"}', method="POST"))
        assert err.value.code == 400
    finally:
        server.shutdown()


def test_guest_hear_transcribes_recordings_like_say(tmp_path):
    import queue
    import urllib.error
    import urllib.request
    mind = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(tmp_path), sm.Spine(M))
    moments, t = queue.Queue(), [100.0]
    heard, langs = iter(["立って", ""]), []
    server = sm.serve_guest(0, mind, moments, sm.Gate(every=4.0, clock=lambda: t[0]),
                            hear=lambda audio, lang: langs.append(lang) or next(heard))
    bare = sm.serve_guest(0, mind, queue.Queue())
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def post(url, body):
        return urllib.request.urlopen(urllib.request.Request(url + "/hear", body, method="POST"))

    try:
        r = urllib.request.urlopen(urllib.request.Request(base + "/hear?lang=en", b"webm bytes", method="POST"))
        assert r.status == 202 and json.loads(r.read())["text"] == "立って" and moments.get_nowait().text == "立って"
        with pytest.raises(urllib.error.HTTPError) as e:
            post(base, b"again")  # the same 4 s gate as /say
        assert e.value.code == 429
        t[0] += 4.0
        r = post(base, b"silence")
        assert r.status == 200 and json.loads(r.read())["text"] == "" and moments.empty()
        assert langs == ["en", None]
        with pytest.raises(urllib.error.HTTPError) as e:
            post(f"http://127.0.0.1:{bare.server_address[1]}", b"x")
        assert e.value.code == 503  # no whisper model on this mind
    finally:
        server.shutdown()
        bare.shutdown()


def test_hearer_decodes_with_ffmpeg_and_drops_silence_and_noise(monkeypatch):
    loud = (3000).to_bytes(2, "little", signed=True) * 16000  # 1 s
    runs, said = [], iter(["こんにちは", "ご視聴ありがとうございました"])

    class Out:
        def __init__(self, pcm):
            self.returncode, self.stdout = 0, pcm

    pcm = [loud, loud, bytes(32000)]
    monkeypatch.setattr(sm, "transcribe", lambda p, cmd, model, lang, extra: runs.append((lang, extra)) or next(said))
    hear = sm.hearer("whisper-cli", "m.bin", "ja", run=lambda cmd, **k: Out(pcm.pop(0)))
    assert hear(b"a") == "こんにちは" and runs[0][0] == "ja" and runs[0][1][-2:] == ("--prompt", sm.PROMPT)
    assert hear(b"b", "en") == "" and runs[1][0] == "en" and "--prompt" not in runs[1][1]  # outro = noise
    assert hear(b"c") == "" and len(runs) == 2  # silence never reaches whisper


def test_llm_reflex_reads_misheard_speech_back_and_the_log_keeps_it(tmp_path):
    class Brain:
        by = "fake"

        def ask(self, system, user, schema):
            assert "盆踊り" in system and "meant" in schema["required"]
            return json.dumps({"action": sm.NEW, "intensity": 0.6, "tempo": 1, "addressed": 0.9,
                               "why": "盆踊りを頼まれた", "meant": "盆踊りをしてください"})

    spine = FakeSpine()
    mind = sm.Mind(sm.LLMReflex(Brain()), sm.Library(tmp_path / "lib.json"), sm.Memory(tmp_path), spine,
                   FakeDesigner())
    entry = mind.handle(sm.Moment("chat", "ボーン踊りをしてください"))
    assert entry["meant"] == "盆踊りをしてください" and entry["text"] == "ボーン踊りをしてください"
    assert "盆踊り" in sm.DESIGN_SYSTEM  # the designer reads it back too (it runs in parallel)


def test_solo_play_combines_todays_motions_at_different_speeds_and_yields_to_people(tmp_path):
    import random
    class Robot:
        def command(self, text):
            return True, "OK"

    spine = FakeSpine()
    spine.robot = Robot()
    settings = sm.Settings(tmp_path)
    mind = sm.Mind(sm.RuleReflex(), sm.Library(tmp_path / "lib.json"), sm.Memory(tmp_path), spine, FakeDesigner())
    mind.settings = settings
    mind.handle(sm.Moment("chat", "くねくねする動きを作って"))  # designed today: "wiggle"
    w = mind.alone_weights()
    assert w["wiggle"] > w["wave"] and not set(sm.Mind.ALONE_SKIP) & set(w)  # never walks or plays dead
    plan = mind.compose(random.Random(3))
    assert 2 <= len(plan) <= 3 and len({n for n, _, _ in plan}) == len(plan)
    assert len({t for _, _, t in plan}) == len(plan)  # each at its own time scale
    assert mind.alone_once(random.Random(3), sleep=lambda s: None) is False  # solo play is off
    settings.update({"alone": True})
    spine.played.clear()
    assert mind.alone_once(random.Random(3), sleep=lambda s: None) and len(spine.played) == len(plan)
    spine.played.clear()

    def someone_talks(s):
        mind.active_at += 1  # a remark or pad press arrives mid-combination
    assert mind.alone_once(random.Random(3), sleep=someone_talks) is False and len(spine.played) == 1
    assert json.loads(sm.Settings(tmp_path).path.read_text())["alone"] is True  # kept across restarts


def test_guest_alone_button_switches_solo_play(tmp_path):
    import queue
    import urllib.error
    import urllib.request
    mind = sm.Mind(sm.RuleReflex(), sm.Library(), sm.Memory(tmp_path), sm.Spine(M))
    mind.settings = sm.Settings(tmp_path)
    server = sm.serve_guest(0, mind, queue.Queue())
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        r = urllib.request.urlopen(urllib.request.Request(base + "/alone", b"on", method="POST"))
        assert json.loads(r.read()) == {"alone": True} and mind.alone
        assert json.loads(urllib.request.urlopen(base + "/latest").read())["alone"] is True
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(urllib.request.Request(base + "/alone", b"live", method="POST"))
        assert e.value.code == 400  # only on/off: no other setting through the guest port
        time.sleep(0.45)  # the pad gate
        urllib.request.urlopen(urllib.request.Request(base + "/alone", b"off", method="POST"))
        assert not mind.alone
    finally:
        server.shutdown()


def test_named_stock_motions_skip_the_reflex(tmp_path):
    class NoReflex:
        by = "never"

        def decide(self, *a, **k):
            raise AssertionError("the reflex must not be asked for a named stock motion")

    lib = sm.Library()
    for text, name in [("Please do a bow.", "bow"), ("おじぎして", "bow"), ("Wave to everyone!", "wave"),
                       ("手を振って", "wave"), ("Now do a one eighty degree rotation.", "turn_left"),
                       ("Turn around 180 degrees", "turn_left"), ("くるっと回って", "turn_left")]:
        assert sm.stock_request(text, lib) == name, text
    for text in ("my elbow hurts", "microwave the rainbow", "寒いね", "dance please", ""):
        assert sm.stock_request(text, lib) is None, text
    spine = FakeSpine()
    mind = sm.Mind(NoReflex(), lib, sm.Memory(tmp_path), spine)
    entry = mind.handle(sm.Moment("chat", "Please do a bow."))
    assert entry["did"] == "bow" and entry["by"] == "stock"
    assert spine.played == [(lib.items["bow"]["spec"], 0.6)]


# ---------------------------------------------------------------- anatomy, corrections, directions
# The prompts below are the ones heard at the exhibition on November 30.

HIGH_FIVE = "右の手でハイタッチをお願いします。"
CORRECTION = "いや、左の手じゃなくて右の手でハイタッチをお願いします。"
OTHER_WAY = "Do a one eighty degree turn the other way."
LEFT_WAVE = "Please wave with your left hand"


def paw_keys(**deg):
    up = [{"joint": j, "deg": d} for j, d in deg.items()]
    return {"kind": "keys", "base": "stand",
            "keys": [{"ms": 500, "ease": "out", "angles": up}, {"ms": 1500, "angles": up}, {"ms": 500, "angles": []}]}


# What the designer made for HIGH_FIVE and called right_paw_high_five: L3 is the front-left foot.
WRONG_PAW = paw_keys(L3=-180, R1=-60, L2=-45, R4=-110)


def design_of(name, about, spec, paw, why="because"):
    return {"name": name, "about": about, "why": why, "raised_paw": paw, "kind": spec["kind"], "base": "stand",
            "hz": 0, "seconds": 0, "axes": [], "joints": [],
            "keys": [{"ms": k["ms"], "ease": k.get("ease", "linear"), "axes": k.get("axes", []),
                      "angles": k.get("angles", [])} for k in spec["keys"]]}


class ScriptBrain:
    """Gives its answers in order and keeps what it was asked."""
    by = "fake"

    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def ask(self, system, user, schema=None):
        self.asked.append({"system": system, "user": user, "schema": schema})
        return json.dumps(self.answers.pop(0), ensure_ascii=False)


def reflex_says(action, meant="", corrects=False):
    return {"action": action, "intensity": 0.8, "tempo": 1, "addressed": 1, "why": "w", "meant": meant,
            "corrects": corrects}


def options(asked):
    return asked["schema"]["properties"]["action"]["enum"]


def fw_range(spec, joint):
    i = [j.name for j in M.joints].index(joint)
    values = [pose[i] for pose in sm.frames(M, spec, intensity=1)]
    return min(values), max(values)


def test_anatomy_is_read_from_the_manifest_with_the_robots_own_left_and_right():
    text = sm.anatomy(M)
    for j in M.joints:
        assert f"- {j.name}: {j.leg}（{sm.LEG_JA[j.leg]}）の {j.role}。" in text
        assert ("右" in sm.LEG_JA[j.leg]) == ("right" in j.leg) and ("前" in sm.LEG_JA[j.leg]) == ("front" in j.leg)
    assert "セサミ自身から見た向き" in text and "R3・L3 が前足" in text and "R1↔L1" in text and "R3↔L3" in text
    assert "- R3: front_right（右前足）の foot。stand = +90、stand からの差分 -180〜+0" in text
    assert "- L1: front_left（左前足）の hip。stand = +45、stand からの差分 -90〜+45" in text
    # the axes kinds play around a crouch, not stand: the numbers come from the motion space
    from sim.motion_space import decode, load_space
    crouch = round(decode(load_space()["center"], M)["R3"])
    assert 40 < crouch < 50 and f"中心姿勢の foot は {crouch:+d}（stand は +90）" in text
    designer = sm.Designer(ScriptBrain(), M)
    assert text in designer.system
    assert designer.schema["properties"]["raised_paw"]["enum"] == [
        "none", "front_right", "back_right", "front_left", "back_left"]
    assert "raised_paw" in designer.schema["required"]


def test_swapping_sides_only_renames_joints_through_the_manifest():
    right = sm.swapped(M, WRONG_PAW)
    assert right["keys"][0]["angles"] == [{"joint": "R3", "deg": -180}, {"joint": "L1", "deg": -60},
                                          {"joint": "R2", "deg": -45}, {"joint": "L4", "deg": -110}]
    assert sm.swapped(M, right) == WRONG_PAW and WRONG_PAW["keys"][0]["angles"][0]["joint"] == "L3"
    assert sm.swapped(M, WRONG_PAW, "front", "back")["keys"][0]["angles"][0] == {"joint": "L4", "deg": -180}
    osc = sm.swapped(M, OSC)
    assert osc["joints"][0] == {"joint": "L1", "amp": 20, "offset": 5, "phase": 0.25}
    # the same internal numbers are mirror images in firmware degrees: R3 goes 180 -> 0, L3 goes 0 -> 180
    assert fw_range(WRONG_PAW, "L3") == (0, 180) and fw_range(WRONG_PAW, "R3") == (180, 180)
    assert fw_range(right, "R3") == (0, 180) and fw_range(right, "L3") == (0, 0)


def test_raised_paw_is_computed_from_the_keys_not_the_name():
    assert sm.raised_paw(M, WRONG_PAW) == "front_left"
    assert sm.raised_paw(M, sm.swapped(M, WRONG_PAW)) == "front_right"
    assert sm.raised_paw(M, KEYS) is None and sm.raised_paw(M, TROT) is None
    lib = sm.Library()
    paws = {n: sm.motion_paw(M, n, v) for n, v in lib.items.items()}
    assert paws["wave"] == "front_left" and paws["point"] == "front_left"  # the stock wave is a left-paw wave
    for symmetric in ("stand", "bow", "pushup", "cute", "shrug", "walk", "turn_left", "turn_right", "dance"):
        assert paws[symmetric] is None, symmetric
    assert sm.label_side("right_paw_high_five", "ハイタッチ") == "right"
    assert sm.label_side("high_five", "左の前足でハイタッチ") == "left"
    assert sm.label_side("upright_sway", "左右にゆれる") is None and sm.label_side("bow", "おじぎ") is None


def test_examples_declare_the_paw_their_keys_raise():
    examples = {e["answer"]["name"]: e for e in sm.example_designs(M)}
    for e in examples.values():
        spec = sm.spec_of(e["answer"])[2]
        assert e["answer"]["raised_paw"] == (sm.raised_paw(M, spec) or sm.NO_PAW)
    assert examples["wave_reference"]["answer"]["raised_paw"] == "front_left"
    right = examples["wave_right_reference"]
    assert right["answer"]["raised_paw"] == "front_right" and "右の手" in right["heard"]
    assert examples["bow_reference"]["answer"]["raised_paw"] == sm.NO_PAW
    # 0.4 s in, the mirrored wave has reached the stock wave's first raised pose with left and right swapped
    pose = list(sm.frames(M, sm.spec_of(right["answer"])[2], hz=20, intensity=1))[8]
    want = dict(M.raw["poses"]["stand"]) | {"L4": 100, "R3": 0, "R2": 90, "L1": 80}  # stock: R4 80, L3 180, L2 90, R1 100
    assert dict(zip((j.name for j in M.joints), pose)) == pytest.approx(want, abs=0.1)
    text = sm.design_examples(M)
    assert "LEFT front paw" in text and '"raised_paw":"front_right"' in text


def test_the_wave_examples_raise_the_paw_they_name_in_mujoco():
    """Physics, not labels: hold each example's raised pose and see which paw is in the air.
    World frame is x forward, y left, so the robot's right is y < 0."""
    import mujoco
    from sim.motion_space import LEGS, Settler
    settler = Settler(M)
    model, data = settler.model, settler.data
    stand = {n: math.degrees(q) for n, q in M.pose_internal("stand").items()}
    examples = {e["answer"]["name"]: e["answer"] for e in sm.example_designs(M)}

    def hold(offsets, seconds=1.5):
        settler.place(stand)
        for pose, t in ((stand, 0.5), ({n: stand[n] + offsets.get(n, 0.0) for n in stand}, seconds)):
            for i, j in zip(settler.act, M.joints):
                data.ctrl[i] = math.radians(pose[j.name])
            for _ in range(int(t / model.opt.timestep)):
                mujoco.mj_step(model, data)
        paws = {leg: data.site_xpos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, leg + "_paw")].copy()
                for leg in LEGS}
        return paws, data.xmat[settler.torso].reshape(3, 3)[2, 2]

    for name, leg, side in (("wave_reference", "front_left", 1), ("wave_right_reference", "front_right", -1)):
        raised = {a["joint"]: a["deg"] for a in examples[name]["keys"][3]["angles"]}
        paws, upright = hold(raised)
        assert paws[leg][2] > 0.08 and side * paws[leg][1] > 0.02, (name, paws)  # 8 cm up, on that side
        assert all(p[2] < 0.02 for other, p in paws.items() if other != leg), (name, paws)  # the rest on the floor
        assert upright > 0.9  # still on its three other paws, not rolled over
        for size in (0.3, 0.65):  # a quieter voice plays a smaller copy: still that paw, still upright
            paws, upright = hold({n: size * d for n, d in raised.items()})
            assert max(paws, key=lambda other: paws[other][2]) == leg and paws[leg][2] > 0.015 and upright > 0.9
    # the unbraced lift the designer invented tips the body over instead (why the brace is taught)
    assert hold({"L3": -180.0})[1] < 0.9


def test_a_declared_paw_moves_wrong_side_keys_and_leaves_the_rest_alone():
    spec, moved = sm.on_declared_paw(M, WRONG_PAW, "front_right")
    assert moved == "front_left" and spec == sm.swapped(M, WRONG_PAW) and sm.raised_paw(M, spec) == "front_right"
    spec, moved = sm.on_declared_paw(M, WRONG_PAW, "back_right")
    assert moved == "front_left" and sm.raised_paw(M, spec) == "back_right"
    for declared in ("front_left", sm.NO_PAW, None, "tail"):
        assert sm.on_declared_paw(M, WRONG_PAW, declared) == (WRONG_PAW, None)
    for untouched in (TROT, KEYS, {"kind": "keys", "base": "stand", "keys": []}, {"kind": "osc", "seconds": 1e12}):
        assert sm.on_declared_paw(M, untouched, "front_right") == (untouched, None)


def test_only_a_plain_stock_request_takes_the_shortcut():
    lib = sm.Library()
    plain = {"Bow, please.": "bow", "Take a bow!": "bow", "お辞儀をしてください": "bow", "Sesame, can you wave?": "wave",
             "手を振ってみて": "wave", "stand up please": "stand", "立ち上がって": "stand",
             "Do a one eighty degree turn.": "turn_left", "Do a cute pose": "cute", "かわいいポーズして": "cute",
             "Can you do a push-up?": "pushup", "腕立て伏せして": "pushup",
             # the name and one side, the robot's own: still no model call, and no longer the same motion
             LEFT_WAVE: "wave", "左の手を振ってください。": "wave", "Please wave with your right hand": "wave_right",
             "右の手を振って": "wave_right", "右手を振ってください": "wave_right", "wave your right paw": "wave_right",
             "Wave with your left paw": "wave", "Wave with your right paw.": "wave_right",  # both played `wave`
             "右に回って": "turn_right", "Turn right": "turn_right", "左に回ってください": "turn_left",
             "Spin left": "turn_left", "Turn to your right": "turn_right"}
    for text, name in plain.items():
        assert sm.stock_request(text, lib) == name, text
        assert sm.stock_offer(text, lib)[:2] == (name, True), text
    # the same motions with something more: both sides, a relation to what came before, a manner
    waves, turns = ("wave", "wave_right"), ("turn_left", "turn_right")
    more = {OTHER_WAY: ("turn_left", turns), "逆に回って": ("turn_left", turns), "turn into a frog": (None, turns),
            "wave with the other hand": ("wave", waves), "両手を振って": ("wave", waves),
            "いや、左の手じゃなくて右の手を振って": ("wave", waves),
            "No, wave with your right hand, not your left": ("wave", waves),
            "Thank them with a deep, grateful bow.": ("bow", ("bow",)), "bow again": ("bow", ("bow",)),
            "右の手でおじぎして": ("bow", ("bow",)), "いや、おじぎじゃなくて": ("bow", ("bow",))}
    for text, (name, family) in more.items():
        assert sm.stock_request(text, lib) is None, text
        assert sm.stock_offer(text, lib) == (name, False, family), text
    for text in (HIGH_FIVE, CORRECTION, "Do a bowel.", "Do a cute pause.", "Do not stand", "回らないで", "右手"):
        assert sm.stock_offer(text, lib) == (None, False, ()), text


def test_left_and_right_waves_are_two_stock_motions_that_need_no_model(tmp_path):
    class NoReflex:
        by = "never"

        def decide(self, *a, **k):
            raise AssertionError("a wave with a named hand needs no model")

    path = tmp_path / "library.json"
    lib, spine = sm.Library(path), FakeSpine()
    # which side each name is on comes from the paw its targets raise, not from the name
    for side, name in {**sm.WAVES, **{"right": "wave_right"}}.items():
        assert side in sm.motion_paw(M, name, lib.items[name]) and "front" in sm.motion_paw(M, name, lib.items[name])
    mind = sm.Mind(NoReflex(), lib, sm.Memory(tmp_path), spine, FakeDesigner())
    left = mind.handle(sm.Moment("voice", LEFT_WAVE))
    assert (left["did"], left["by"]) == ("wave", "stock") and spine.played[-1][0] == {"kind": "firmware", "name": "wave"}
    for text in ("Please wave with your right hand", "右の手を振ってください。"):
        right = mind.handle(sm.Moment("voice", text))
        assert (right["did"], right["by"]) == ("wave_right", "stock") and "design" not in right
    spec = spine.played[-1][0]
    assert spec == {**sm.swapped(M, sm.stock_spec(M, "wave")), "fixed": True}
    # the mirror is the stock wave's targets exactly, whatever the voice's intensity: the right front
    # foot swings 180 <-> 0 and waves back to 80, the left front foot never leaves stand
    for intensity in (0.0, 0.6, 1.0):
        poses = [dict(zip((j.name for j in M.joints), pose)) for pose in sm.frames(M, spec, intensity=intensity)]
        assert {p["L3"] for p in poses} == {0} and {p["R1"] for p in poses} == {135}
        assert min(p["R3"] for p in poses) == 0 and poses[-1] == pytest.approx(M.raw["poses"]["stand"], abs=0.1)
        waving = poses[8:84]  # 0.4 s to 4.2 s: after the lift, before the return to stand
        assert all(p["L4"] == 100 and p["R2"] == 90 and p["L1"] == 80 and 0 <= p["R3"] <= 80 for p in waving)
        assert {0, 80} <= {p["R3"] for p in waving}
    # a stock mirror is not a learned motion: never saved, never rejected, listed with the stock pads
    lib.add("hop", "ぴょん", KEYS)
    assert list(json.loads(path.read_text())) == ["hop"] and not lib.reject("wave_right", "no")
    pads = json.loads(sm.motions(mind))
    assert pads[0] == {"name": "hop", "about": "ぴょん", "stock": False}
    assert {"name": "wave_right", "about": "右の前足で手を振る", "stock": True} in pads
    assert mind.play("wave_right")["did"] == "wave_right"  # and it plays from its pad
    # a learned motion that already has the name keeps it; the mirror takes another
    path.write_text(json.dumps({"wave_right": {"about": "みぎにゆれる", "spec": OSC}}))
    taken = sm.Library(path)
    assert taken.items["wave_right"]["spec"] == OSC and taken.stock_name("wave_right") == "wave_right_stock"
    assert sm.stock_request("Please wave with your right hand", taken) == "wave_right_stock"


def test_a_turn_the_other_way_and_the_other_hand_are_interpreted_not_shortcut(tmp_path):
    brain = ScriptBrain(reflex_says("turn_right"), reflex_says("wave_right"), reflex_says(sm.NEW))
    lib, spine = sm.Library(tmp_path / "lib.json"), FakeSpine()
    mind = sm.Mind(sm.LLMReflex(brain), lib, sm.Memory(tmp_path), spine)
    first = mind.handle(sm.Moment("chat", "Do a one eighty degree turn."))
    assert (first["did"], first["by"]) == ("turn_left", "stock") and not brain.asked  # plain: no model call

    entry = mind.handle(sm.Moment("chat", OTHER_WAY))
    asked = brain.asked[0]
    assert options(asked) == ["turn_left", "turn_right", sm.NEW, sm.NONE]  # only the stock motions it mentions
    assert "直前のやりとり" in asked["user"] and "「Do a one eighty degree turn.」→ turn_left（左に回る）" in asked["user"]
    assert "直前が turn_left なら turn_right" in asked["system"] and "corrects" in asked["schema"]["required"]
    assert (entry["did"], entry["by"]) == ("turn_right", "llm:fake")
    assert spine.played[-1][0] == {"kind": "firmware", "name": "turn_right"}
    assert "聞こえたこと（chat）:「" in asked["user"] and "音量" not in asked["user"]  # typed: no loudness to report
    loud = ScriptBrain(reflex_says(sm.NONE))
    sm.LLMReflex(loud).decide(sm.Moment("voice", "こんにちは", loudness=1234.0), lib)
    assert "聞こえたこと（voice, 音量 1234）:「こんにちは」" in loud.asked[0]["user"]  # a microphone's is real

    assert mind.handle(sm.Moment("chat", LEFT_WAVE))["by"] == "stock" and len(brain.asked) == 1
    entry = mind.handle(sm.Moment("chat", "Now wave with the other hand"))
    asked = brain.asked[1]
    assert options(asked) == ["wave", "wave_right", sm.NEW, sm.NONE]
    assert '"wave": "前足で手を振る［実際に上がるのは左前足］［標準の動き］"' in asked["user"]
    assert '"wave_right": "右の前足で手を振る［実際に上がるのは右前足］［標準の動き］"' in asked["user"]
    assert "→ wave（前足で手を振る［実際に上がるのは左前足］）" in asked["user"]  # what "the other" is the other of
    assert entry["did"] == "wave_right" and spine.played[-1][0]["fixed"]

    entry = mind.handle(sm.Moment("chat", "Wave both hands at once"))  # no designer here: it says so
    assert options(brain.asked[2]) == ["wave", "wave_right", sm.NEW, sm.NONE] and entry["did"] == sm.NONE
    assert entry["note"] == "no designer" and len(spine.played) == 4


def test_reflexes_that_cannot_interpret_keep_the_named_stock_motion(tmp_path):
    class Overloaded:
        by = "fake"

        def ask(self, *a):
            raise RuntimeError("overloaded")  # like the SDK's API errors: not an OSError

    for reflex in (sm.RuleReflex(), BrokenReflex(), sm.LLMReflex(Overloaded())):
        spine = FakeSpine()
        mind = sm.Mind(reflex, sm.Library(), sm.Memory(), spine)
        entry = mind.handle(sm.Moment("chat", OTHER_WAY))
        assert (entry["did"], entry["by"]) == ("turn_left", "stock"), reflex
        assert spine.played == [({"kind": "firmware", "name": "turn_left"}, 0.6)]


def test_a_motion_named_right_that_raises_the_left_paw_is_kept_but_never_reused(tmp_path):
    path = tmp_path / "library.json"
    lib = sm.Library(path)
    lib.add("right_paw_high_five", "右の前足でハイタッチ", WRONG_PAW)
    lib.add("moonwalk", "ムーンウォーク", TROT)
    saved = json.loads(path.read_text())
    assert sm.raised_paw(M, WRONG_PAW) == "front_left"
    assert not sm.reusable(M, "right_paw_high_five", lib.items["right_paw_high_five"])
    assert sm.reusable(M, "moonwalk", lib.items["moonwalk"])

    reflex = ScriptBrain(reflex_says(sm.NEW, HIGH_FIVE), reflex_says("right_paw_high_five_2", HIGH_FIVE),
                         reflex_says("moonwalk"))
    # the designer repeats its mistake: it says front_right and moves the front-left joints
    designer = ScriptBrain(design_of("right_paw_high_five", "右の前足でハイタッチ", WRONG_PAW, "front_right"),
                           design_of("unused", "使わない", WRONG_PAW, "front_left"),
                           design_of("unused", "使わない", WRONG_PAW, "front_left"))
    spine = FakeSpine()
    mind = sm.Mind(sm.LLMReflex(reflex), lib, sm.Memory(tmp_path), spine, sm.Designer(designer, M))
    entry = mind.handle(sm.Moment("chat", HIGH_FIVE))
    assert options(reflex.asked[0]) == ["moonwalk", sm.NEW, sm.NONE]  # the mislabelled motion is not offered
    assert "right_paw_high_five" not in reflex.asked[0]["user"]
    assert entry["did"] == "right_paw_high_five_2" and "[front_left → front_right]" in entry["design"]["why"]
    played = spine.played[-1][0]
    assert played == sm.swapped(M, WRONG_PAW) and sm.raised_paw(M, played) == "front_right"
    assert fw_range(played, "R3") == (0, 180) and fw_range(played, "L3") == (0, 0)  # right foot moves, left stays

    again = mind.handle(sm.Moment("chat", HIGH_FIVE))
    menu = reflex.asked[1]["user"]
    assert options(reflex.asked[1]) == ["moonwalk", "right_paw_high_five_2", sm.NEW, sm.NONE]
    assert '"right_paw_high_five_2": "右の前足でハイタッチ［実際に上がるのは右前足］"' in menu
    assert again["did"] == "right_paw_high_five_2" and "design" not in again

    # nothing was deleted or rewritten: the old entry is on disk and on the pads, and a good motion still replays
    now = json.loads(path.read_text())
    assert now["right_paw_high_five"] == saved["right_paw_high_five"] and now["moonwalk"] == saved["moonwalk"]
    assert list(now) == ["right_paw_high_five", "moonwalk", "right_paw_high_five_2"]
    assert "right_paw_high_five" in [m["name"] for m in json.loads(sm.motions(mind))]
    assert mind.play("right_paw_high_five")["did"] == "right_paw_high_five"
    assert mind.handle(sm.Moment("chat", "Do the moonwalk again!"))["did"] == "moonwalk"
    assert spine.played[-1][0] == TROT
    assert '"moonwalk": "ムーンウォーク［低い構えの全身の動き。' in reflex.asked[2]["user"]


def test_a_correction_rejects_the_motion_before_it_and_designs_again(tmp_path):
    path = tmp_path / "library.json"
    lib = sm.Library(path)
    lib.add("paw_high_five", "前足でハイタッチ", WRONG_PAW)  # no side in its label: only the keys tell
    # the reflex reuses the same motion for the correction, as it did at the exhibition
    reflex = ScriptBrain(reflex_says("paw_high_five", HIGH_FIVE),
                         reflex_says("paw_high_five", CORRECTION, corrects=True), reflex_says(sm.NEW, HIGH_FIVE))
    fixed = design_of("right_paw_high_five", "右の前足でハイタッチ", sm.swapped(M, WRONG_PAW), "front_right")
    designer = ScriptBrain(fixed, fixed, fixed)
    spine = FakeSpine()
    mind = sm.Mind(sm.LLMReflex(reflex), lib, sm.Memory(tmp_path), spine, sm.Designer(designer, M))
    assert mind.handle(sm.Moment("chat", HIGH_FIVE))["did"] == "paw_high_five"
    assert '"paw_high_five": "前足でハイタッチ［実際に上がるのは左前足］"' in reflex.asked[0]["user"]

    entry = mind.handle(sm.Moment("chat", CORRECTION))
    before = "「右の手でハイタッチをお願いします。」→ paw_high_five（前足でハイタッチ［実際に上がるのは左前足］）"
    assert before in reflex.asked[1]["user"] and before in designer.asked[1]["user"]
    assert "同じ動きを繰り返さず" in designer.asked[1]["user"] and CORRECTION in designer.asked[1]["user"]
    assert entry["action"] == "paw_high_five" and entry["corrects"] is True  # what the reflex said
    assert entry["did"] == "right_paw_high_five" and entry["note"].startswith("rejected paw_high_five; new motion")
    assert sm.raised_paw(M, spine.played[-1][0]) == "front_right"

    # rejected is a mark on the entry, written to disk; the entry itself stays and still plays from its pad
    assert json.loads(path.read_text())["paw_high_five"] == {"about": "前足でハイタッチ", "spec": WRONG_PAW,
                                                           "rejected": CORRECTION}
    assert not list(tmp_path.glob("*.tmp"))
    reloaded = sm.Library(path)
    assert not sm.reusable(M, "paw_high_five", reloaded.items["paw_high_five"])
    assert not reloaded.reject("wave", "no") and not reloaded.reject("nothing", "no")  # stock motions cannot be
    assert "rejected" not in reloaded.items["wave"]
    mind.handle(sm.Moment("chat", HIGH_FIVE))
    assert options(reflex.asked[2]) == ["right_paw_high_five", sm.NEW, sm.NONE]


def test_a_correction_never_replays_what_it_corrects_and_needs_a_recent_exchange(tmp_path):
    lib = sm.Library()
    lib.add("spin", "くるくる", OSC)
    now = [100.0]
    reflex = ScriptBrain(reflex_says("spin"), reflex_says("spin", corrects=True), reflex_says("spin", corrects=True))
    mind = sm.Mind(sm.LLMReflex(reflex), lib, sm.Memory(), FakeSpine(), clock=lambda: now[0])
    assert mind.handle(sm.Moment("chat", "くるくるして"))["did"] == "spin"
    entry = mind.handle(sm.Moment("chat", "違う、そうじゃない"))  # no designer: nothing rather than the same again
    assert entry["did"] == sm.NONE and lib.items["spin"]["rejected"] == "違う、そうじゃない"
    del lib.items["spin"]["rejected"]
    now[0] += 3600  # an hour later there is no "previous motion" to correct
    assert mind.context().recent == ()
    assert mind.handle(sm.Moment("chat", "違う"))["did"] == "spin" and "rejected" not in lib.items["spin"]


def test_a_stock_request_read_back_from_misheard_speech_plays_the_stock_motion(tmp_path):
    lib = sm.Library(tmp_path / "lib.json")
    small_bow = {"kind": "axes_keys", "keys": [{"ms": 600, "axes": [{"axis": "pitch", "value": -5},
                                                                    {"axis": "height", "value": -5}]},
                                               {"ms": 600, "axes": []}]}
    lib.add("polite_bow_please", "ていねいなおじぎ", small_bow)
    # November 30: "Do a bowel." was read back as "Do a bow." and still answered with the small learned bow
    reflex = ScriptBrain(reflex_says("polite_bow_please", "Do a bow."), reflex_says(sm.NEW, "Do a cute pose."),
                         reflex_says("polite_bow_please", "Thank them with a deep, grateful bow."))
    spine = FakeSpine()
    mind = sm.Mind(sm.LLMReflex(reflex), lib, sm.Memory(tmp_path), spine, FakeDesigner())
    entry = mind.handle(sm.Moment("chat", "Do a bowel."))
    assert (entry["did"], entry["by"], entry["meant"]) == ("bow", "stock", "Do a bow.")
    assert spine.played[-1] == ({"kind": "firmware", "name": "bow"}, 0.6)
    assert "低い構えの全身の動き" in reflex.asked[0]["user"] and '"Do a bowel." → "Do a bow."' in reflex.asked[0]["system"]
    entry = mind.handle(sm.Moment("chat", "Do a cute pause."))
    assert (entry["did"], entry["by"]) == ("cute", "stock") and "design" not in entry
    assert "wiggle" not in lib.items  # the early design for the misheard words was dropped
    # a bow asked for with more than its name stays the reflex's choice: stock does not replace expression
    entry = mind.handle(sm.Moment("chat", "Thank them with a deep, grateful bowel."))
    assert (entry["did"], entry["by"]) == ("polite_bow_please", "llm:fake")


def test_the_designer_designs_what_the_reflex_read_not_its_own_guess(tmp_path):
    from threading import Event

    reflex = ScriptBrain(reflex_says(sm.NEW, "お試しください"), reflex_says(sm.NEW, "寒いね。"))
    keys = {"kind": "keys", "base": "stand", "keys": [{"ms": 300, "angles": [{"joint": "R1", "deg": 10}]}]}
    designer = ScriptBrain(design_of("please_ask", "お尋ねください", keys, "none"),
                           design_of("please_try", "お試しください", keys, "none"),
                           design_of("shiver", "ぶるぶる", keys, "none"))
    # This scenario scripts the speculative request first. Thread scheduling
    # alone cannot guarantee which fake consumes its queued answer first.
    guessed = Event()
    design_ask, reflex_ask = designer.ask, reflex.ask
    def guess(*args, **kwargs):
        result = design_ask(*args, **kwargs)
        guessed.set()
        return result
    def interpret(*args, **kwargs):
        assert guessed.wait(5), "speculative designer did not start"
        return reflex_ask(*args, **kwargs)
    designer.ask, reflex.ask = guess, interpret
    lib = sm.Library(tmp_path / "lib.json")
    mind = sm.Mind(sm.LLMReflex(reflex), lib, sm.Memory(tmp_path), FakeSpine(), sm.Designer(designer, M))
    entry = mind.handle(sm.Moment("chat", "お問いください。"))
    assert "聞こえたこと（chat）:「お問いください。」" in designer.asked[0]["user"]  # the early, independent guess
    assert "聞こえたこと（chat）:「お試しください」" in designer.asked[1]["user"]
    assert "音声認識の元の文は「お問いください。」" in designer.asked[1]["user"]
    assert entry["did"] == "please_try" and "please_ask" not in lib.items
    assert (entry["text"], entry["meant"]) == ("お問いください。", "お試しください")
    # heard right (the reflex only changed punctuation): the early design is used, no second call
    assert mind.handle(sm.Moment("chat", "寒いね"))["did"] == "shiver" and len(designer.asked) == 3


def test_library_saves_whole_files_and_loads_what_older_versions_wrote(tmp_path):
    path = tmp_path / "library.json"
    path.write_text(json.dumps({"hop": {"about": "ぴょん", "spec": KEYS}}))  # before `rejected` existed
    lib = sm.Library(path)
    assert sm.reusable(M, "hop", lib.items["hop"])
    lib.add("hop", "ぴょんぴょん", OSC)
    assert list(json.loads(path.read_text())) == ["hop", "hop_2"] and not list(tmp_path.glob("*.tmp"))
    assert sm.Library(path).items["hop"] == {"about": "ぴょん", "spec": KEYS}
