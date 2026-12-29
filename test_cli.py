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
        for _ in range(100):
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
print("CLI checks passed")
