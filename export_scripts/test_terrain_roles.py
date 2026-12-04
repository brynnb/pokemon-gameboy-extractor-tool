import sqlite3
import tempfile
from pathlib import Path
import unittest

from export_terrain_roles import build_terrain_roles_catalog, export_terrain_roles


class TerrainRolesExportTest(unittest.TestCase):
    def test_discovers_cliff_and_shore_autotile_roles_and_exposed_borders(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.db"
            out_path = Path(tmp) / "terrain-roles.json"
            conn = sqlite3.connect(str(db_path))
            try:
                conn.executescript(
                    """
                    CREATE TABLE maps (id INTEGER PRIMARY KEY, name TEXT, is_overworld INTEGER);
                    CREATE TABLE tile_images (id INTEGER PRIMARY KEY, image_path TEXT);
                    CREATE TABLE tiles (
                        x INTEGER, y INTEGER, map_id INTEGER, tile_image_id INTEGER,
                        is_overworld INTEGER, collision_type INTEGER, raw_encounter_tile_id INTEGER
                    );
                    INSERT INTO maps VALUES (1, 'TEST_ROUTE', 1);
                    INSERT INTO tile_images VALUES
                        (10, 'tile_images/water.png'),
                        (11, 'tile_images/shore_n.png'),
                        (12, 'tile_images/shore_w.png'),
                        (13, 'tile_images/shore_e.png'),
                        (14, 'tile_images/shore_nw.png'),
                        (15, 'tile_images/shore_ne.png'),
                        (20, 'tile_images/rock.png'),
                        (21, 'tile_images/cliff_n.png'),
                        (22, 'tile_images/cliff_s.png'),
                        (23, 'tile_images/cliff_w.png'),
                        (24, 'tile_images/cliff_e.png'),
                        (25, 'tile_images/cliff_nw.png'),
                        (26, 'tile_images/cliff_ne.png'),
                        (27, 'tile_images/cliff_sw.png'),
                        (28, 'tile_images/cliff_se.png'),
                        (30, 'tile_images/tall_grass.png');
                    """
                )
                # Build a 4x4 enclosed mountain (x=0..3, y=0..3) and a 4x3 water pool (x=5..8, y=0..2)
                tiles = [
                    # Mountain top row
                    (0, 0, 1, 25, 1, 0, 0), (1, 0, 1, 21, 1, 0, 0), (2, 0, 1, 21, 1, 0, 0), (3, 0, 1, 26, 1, 0, 0),
                    # Mountain middle rows
                    (0, 1, 1, 23, 1, 0, 0), (1, 1, 1, 20, 1, 0, 0), (2, 1, 1, 20, 1, 0, 0), (3, 1, 1, 24, 1, 0, 0),
                    (0, 2, 1, 23, 1, 0, 0), (1, 2, 1, 20, 1, 0, 0), (2, 2, 1, 20, 1, 0, 0), (3, 2, 1, 24, 1, 0, 0),
                    # Mountain bottom row
                    (0, 3, 1, 27, 1, 0, 0), (1, 3, 1, 22, 1, 0, 0), (2, 3, 1, 22, 1, 0, 0), (3, 3, 1, 28, 1, 0, 0),
                    # Water pool
                    (5, 0, 1, 14, 1, 2, 0), (6, 0, 1, 11, 1, 2, 0), (7, 0, 1, 11, 1, 2, 0), (8, 0, 1, 15, 1, 2, 0),
                    (5, 1, 1, 12, 1, 2, 0), (6, 1, 1, 10, 1, 2, 0), (7, 1, 1, 10, 1, 2, 0), (8, 1, 1, 13, 1, 2, 0),
                    (5, 2, 1, 12, 1, 2, 0), (6, 2, 1, 10, 1, 2, 0), (7, 2, 1, 10, 1, 2, 0), (8, 2, 1, 13, 1, 2, 0),
                    # Tall grass patch
                    (4, 1, 1, 30, 1, 1, 82), (4, 2, 1, 30, 1, 1, 82),
                ]
                conn.executemany("INSERT INTO tiles VALUES (?, ?, ?, ?, ?, ?, ?)", tiles)
                conn.commit()
            finally:
                conn.close()

            catalog = export_terrain_roles(db_path, out_path)
            self.assertTrue(out_path.is_file())
            self.assertEqual(catalog["overworldBounds"]["width"], 9)
            self.assertEqual(catalog["overworldBounds"]["height"], 4)
            self.assertEqual(catalog["roles"]["water"]["tileImageId"], 10)
            self.assertEqual(catalog["roles"]["tallGrass"]["tileImageId"], 30)
            cliff = catalog["roles"]["cliff"]
            self.assertEqual(cliff["interior"]["tileImageId"], 20)
            self.assertEqual(cliff["north"]["tileImageId"], 21)
            self.assertEqual(cliff["south"]["tileImageId"], 22)
            self.assertEqual(cliff["west"]["tileImageId"], 23)
            self.assertEqual(cliff["east"]["tileImageId"], 24)
            self.assertEqual(cliff["nw"]["tileImageId"], 25)
            self.assertEqual(cliff["ne"]["tileImageId"], 26)
            self.assertEqual(cliff["sw"]["tileImageId"], 27)
            self.assertEqual(cliff["se"]["tileImageId"], 28)
            shore = catalog["roles"]["shore"]
            self.assertEqual(shore["north"]["tileImageId"], 11)
            self.assertEqual(shore["west"]["tileImageId"], 12)
            self.assertEqual(shore["east"]["tileImageId"], 13)
            self.assertEqual(shore["nw"]["tileImageId"], 14)
            self.assertEqual(shore["ne"]["tileImageId"], 15)
            self.assertEqual(len(catalog["exposedBorders"]), 1)
            self.assertGreater(catalog["exposedBorders"][0]["mountainEdgeTiles"], 0)


if __name__ == "__main__":
    unittest.main()
