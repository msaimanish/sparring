"""WP 0.1. Passes as shipped: it proves your Python and NumPy match the document."""
import hashlib


def test_world_digest(world, answers):
    h = hashlib.sha256()
    for r in world:
        for s in range(10):
            for q in r.samples[s]:
                h.update(f"{r.round_id} {s} {q.t:.2f} {q.x:.1f} {q.y:.1f}\n".encode())
        for e in r.events:
            h.update(f"{r.round_id} {e.kind} {e.slot} {e.t:.2f}\n".encode())
    assert h.hexdigest()[:16] == answers["world"]
