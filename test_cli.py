import os
import subprocess as sp
import tempfile
from pathlib import Path

exe = Path(__file__).resolve().with_name("devtime")


def run(*args, code=0, **opts):
    p = sp.run([exe, *args], capture_output=True, text=True, timeout=10, **opts)
    assert p.returncode == code, (p.returncode, p.stdout, p.stderr)
    return p.stdout + p.stderr


with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    import datetime
    import runpy
    import signal
    import time

    os.environ["XDG_DATA_HOME"] = d + "/db"
    assert "Total 0" in run("today")
    run("today", "--idle", "0m", code=2)
    sp.check_call(["git", "init", "-q"])
    for k, v in [("user.name", "Tester"), ("user.email", "test@example.org")]:
        sp.check_call(["git", "config", k, v])
    for minute in [0, 10, 20, 120, 130]:
        date = datetime.datetime.combine(
            datetime.date.today(), datetime.time(9)
        ) + datetime.timedelta(minutes=minute)
        sp.check_call(
            [
                "git",
                "commit",
                "--allow-empty",
                "-qm",
                "sample",
                "--date",
                date.isoformat(),
            ]
        )
    for _ in range(2):
        run("import-git", ".")
    assert "Total 30" in run("today")
    db = runpy.run_path(str(exe))["database"]()
    assert db.execute("select count(*) from event").fetchone() == (5,)
    Path(".gitignore").write_text("db/\nignore\n")
    p = sp.Popen([exe, "track", "."], stdout=sp.PIPE)
    try:
        assert p.stdout.readline().strip() == b"Tracking"
        Path("ignore").write_text("private")
        Path("file").write_text("secret")
        for _ in range(250):
            if db.execute("select count(*) from event where source='save'").fetchone()[
                0
            ]:
                break
            time.sleep(0.02)
        else:
            raise AssertionError("no event")
    finally:
        p.send_signal(signal.SIGINT)
        p.wait(timeout=5)
    assert b"secret" not in Path("db/devtime/activity.sqlite").read_bytes()
    assert db.execute("select count(*) from project").fetchone() == (1,)
    with db:
        db.execute("delete from event")
        midnight = int(
            datetime.datetime.combine(
                datetime.date.today(), datetime.time()
            ).timestamp()
        )
        db.executemany(
            "insert into event values(?,?,?)",
            [
                (1, midnight - 600, "git"),
                (1, midnight + 600, "git"),
                (2, midnight + 1200, "git"),
                (1, midnight + 1800, "git"),
            ],
        )
    assert "Total 10 min" in run("today")
    assert "Heatmap" in run("week")
    split = runpy.run_path(str(exe))["split_hours"]
    os.environ["TZ"] = "America/New_York"
    time.tzset()
    for day, hour, seconds in [
        (datetime.date(2025, 3, 9), 2, 0),
        (datetime.date(2025, 11, 2), 1, 7200),
    ]:
        start = int(datetime.datetime.combine(day, datetime.time()).timestamp())
        cells = [[0] * 24 for _ in range(7)]
        split(cells, start - 60, start + 14400)
        assert cells[6][hour] == seconds and cells[5][23] == 60
        assert sum(map(sum, cells)) == 14460
print("CLI checks passed")

with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    os.environ["XDG_DATA_HOME"] = d + "/storage"
    assert "2026-04-15" in run("today", "--date", "2026-04-15")
    run("today", "--date", "2026-02-30", code=2)
    assert "missing" in run("track", "missing", code=2)
    assert "Mon" in run("week")
    db = runpy.run_path(str(exe))["database"]()
    with db:
        db.execute("insert into project values(1,?)", (str(Path.cwd()),))
        db.executemany(
            "insert into event values(?,?,'save')",
            [
                (1, midnight),
                (1, midnight + 600),
                (2, midnight + 800),
                (1, midnight + 900),
            ],
        )
    s = run(
        "today",
        "--date",
        datetime.datetime.fromtimestamp(midnight).date().isoformat(),
        "--project",
        ".",
        "--explain",
    )
    assert "switch" in s and "600 s" in s and "Total 10 min" in s
