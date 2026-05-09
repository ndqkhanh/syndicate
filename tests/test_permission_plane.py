from syndicate.permission_plane import Decision, PermissionPlane, Rule


def test_deny_wins():
    plane = PermissionPlane(
        rules=[
            Rule(id="allow-all", operation="*", decision=Decision.ALLOW),
            Rule(id="deny-drop", operation="db.drop.*", decision=Decision.DENY),
        ]
    )
    d = plane.evaluate("db.drop.table", target="t=users")
    assert d.decision == Decision.DENY


def test_first_match_wins_below_deny():
    plane = PermissionPlane(
        rules=[
            Rule(id="read-auto", operation="*.read", decision=Decision.ALLOW),
            Rule(id="default-ask", operation="*", decision=Decision.ASK),
        ]
    )
    assert plane.evaluate("foo.read").decision == Decision.ALLOW
    assert plane.evaluate("foo.write").decision == Decision.ASK


def test_default_is_ask():
    assert PermissionPlane().evaluate("anything").decision == Decision.ASK


def test_condition_filters_match():
    plane = PermissionPlane(
        rules=[
            Rule(
                id="only-prod",
                operation="service.restart",
                decision=Decision.ALLOW,
                condition=lambda ctx: ctx.get("env") == "prod",
            ),
            Rule(id="fallback", operation="*", decision=Decision.ASK),
        ]
    )
    assert plane.evaluate("service.restart", context={"env": "prod"}).decision == Decision.ALLOW
    assert plane.evaluate("service.restart", context={"env": "staging"}).decision == Decision.ASK


def test_condition_exception_fails_match_safely():
    def boom(_ctx):
        raise RuntimeError("oops")

    plane = PermissionPlane(
        rules=[
            Rule(id="boom", operation="*", decision=Decision.ALLOW, condition=boom),
            Rule(id="default", operation="*", decision=Decision.ASK),
        ]
    )
    d = plane.evaluate("x")
    assert d.decision == Decision.ASK
