"""WP 3.1 and 3.2. Skipped until PyTorch is installed."""
import dataclasses
import pytest
torch = pytest.importorskip("torch")


def test_parameter_counts(answers):
    from sparring.model import Net
    n = lambda net: sum(p.numel() for p in net.parameters())
    assert n(Net(35)) == answers["params_haven"]
    assert n(Net(8, d=64, layers=2, ff=256)) == answers["params_yard"]


def test_slot_order_does_not_matter(qs):
    from sparring.model import Net, encode
    torch.manual_seed(0)
    net = Net(8, d=64, layers=2, ff=256).eval()
    v = next(q.view for q in qs["test"] if len(q.view.known) > 3)
    o = [3, 1, 4, 0, 2]
    f = lambda t: tuple(t[i] for i in o)
    w = dataclasses.replace(v, areas=f(v.areas), ages=f(v.ages), alive=f(v.alive), agents=f(v.agents), loadouts=f(v.loadouts))
    with torch.no_grad():
        a, b = net(encode([v], 8))[0][0], net(encode([w], 8))[0][0]
    assert torch.allclose(a[o], b, atol=1e-5)


def test_padding_does_not_matter(qs):
    from sparring.model import Net, encode
    torch.manual_seed(0)
    net = Net(8, d=64, layers=2, ff=256).eval()
    v = next(q.view for q in qs["test"] if 0 < len(q.view.known) < 6)
    b = encode([v], 8)
    c = {k: t.clone() for k, t in b.items()}
    c["kind"][~c["emask"]] = 3
    c["enum"][~c["emask"]] = 9.0
    with torch.no_grad():
        assert torch.allclose(net(b)[1], net(c)[1], atol=1e-6)
