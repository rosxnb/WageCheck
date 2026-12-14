from wagecheck.cli import main
from wagecheck.models import PayFacts
from wagecheck.store import DecisionStore


def test_replay_and_audit_commands(tmp_path, capsys):
    saved = DecisionStore(tmp_path / "d.db").record(PayFacts())
    assert main(["replay", saved.id, "--db", str(tmp_path / "d.db")]) == 0
    assert main(["replay", "nope", "--db", str(tmp_path / "d.db")]) == 2
    assert "Same decision" in capsys.readouterr().out

    payroll = tmp_path / "p.csv"
    payroll.write_text("worker,state\nA,CA\n")
    assert main(["audit", str(payroll)]) == 0
    assert "1 needs_info" in capsys.readouterr().err
    payroll.write_text("nothing,here\n")
    assert main(["audit", str(payroll)]) == 2
