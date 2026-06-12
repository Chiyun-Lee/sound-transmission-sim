import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from geometry import segments_intersect, simulate, sunflower_points


class TestSegmentsIntersect(unittest.TestCase):
    def test_crossing(self):
        self.assertTrue(segments_intersect((0, 0), (10, 10), (0, 10), (10, 0)))

    def test_not_crossing(self):
        self.assertFalse(segments_intersect((0, 0), (1, 1), (5, 5), (6, 6)))

    def test_parallel(self):
        self.assertFalse(segments_intersect((0, 0), (10, 0), (0, 1), (10, 1)))


class TestSunflower(unittest.TestCase):
    def test_count_and_radius(self):
        pts = sunflower_points(500, 100)
        self.assertEqual(len(pts), 500)
        self.assertTrue(all(math.hypot(x, y) <= 100 + 1e-9 for x, y in pts))


class TestSimulate(unittest.TestCase):
    def test_ray_shortened_by_penalty(self):
        # Source at origin, one point straight right at distance 100, a wall at x=50.
        source = (0, 0)
        observer = (0, 0)
        walls = [((50, -20), (50, 20), "low")]
        points = [(100, 0)]
        ep = simulate(source, observer, walls, points, {"low": 30})[0]
        # Reach = 100 - 30 = 70, along +x.
        self.assertAlmostEqual(ep.x, 70, places=6)
        self.assertAlmostEqual(ep.y, 0, places=6)

    def test_no_wall_full_reach(self):
        ep = simulate((0, 0), (0, 0), [], [(100, 0)], {})[0]
        self.assertAlmostEqual(ep.x, 100, places=6)

    def test_observer_behind_wall_hears_nothing(self):
        # Endpoint at (100, 0); observer at (200, 0); wall between them at x=150.
        source = (0, 0)
        observer = (200, 0)
        walls = [((150, -20), (150, 20), "low")]
        ep = simulate(source, observer, walls, [(100, 0)], {"low": 0})[0]
        self.assertFalse(ep.heard)

    def test_clear_los_is_heard(self):
        ep = simulate((0, 0), (200, 0), [], [(100, 0)], {})[0]
        self.assertTrue(ep.heard)


if __name__ == "__main__":
    unittest.main()
