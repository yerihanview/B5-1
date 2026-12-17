"""감사에서 확인한 경계 조건과 자료구조 불변식을 검증한다."""

from pathlib import Path
import subprocess
import sys
import unittest

from miniredis import BST, DoublyLinkedList, MiniRedis
from miniredis.cli import ERROR_NOT_INTEGER, execute, tokenize
from miniredis.engine import MAX_INTEGER, MIN_INTEGER, OutOfMemoryError


class EngineRegressionTests(unittest.TestCase):
    def test_long_integer_leaves_repl_running(self):
        root = Path(__file__).resolve().parents[1]
        oversized = "9" * 4301
        zero = "0" * 4301
        commands = (
            f"SET k v\nCONFIG SET maxmemory {oversized}\n"
            f"EXPIRE k {oversized}\nCONFIG SET maxmemory {zero}\nDBSIZE\n"
        )
        result = subprocess.run(
            [sys.executable, str(root / "main.py")],
            input=commands, capture_output=True, text=True, check=True,
        )
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout.count(ERROR_NOT_INTEGER), 2)
        self.assertIn("mini-redis> OK\nmini-redis> (integer) 1\n", result.stdout)

    def test_signed_integer_boundaries_and_ttl_rounding(self):
        now = [1_000_000.125]
        redis = MiniRedis(clock=lambda: now[0])
        redis.set("a", "x")
        self.assertEqual(redis.expire("a", str(MAX_INTEGER)), 1)
        self.assertEqual(redis.ttl("a"), MAX_INTEGER)
        now[0] += 1.25
        self.assertEqual(redis.ttl("a"), MAX_INTEGER - 1)
        self.assertEqual(redis.expire("a", str(MIN_INTEGER)), 1)
        self.assertEqual(redis.ttl("a"), -2)
        self.assertEqual(
            execute(redis, f"EXPIRE a {MIN_INTEGER - 1}")[0],
            [ERROR_NOT_INTEGER],
        )
        live_clock = MiniRedis()
        live_clock.set("a", "x")
        live_clock.expire("a", MAX_INTEGER)
        self.assertLessEqual(live_clock.ttl("a"), MAX_INTEGER)

    def test_compaction_preserves_live_ttls(self):
        now = [0]
        redis = MiniRedis(clock=lambda: now[0])
        redis.set("a", "x")
        redis.set("b", "y")
        redis.expire("b", 2)
        for seconds in range(1, 1001):
            redis.expire("a", seconds)
        self.assertLessEqual(redis.ttl_heap_size(), 68)
        now[0] = 2
        self.assertEqual(redis.keys(), ["a"])
        self.assertEqual(redis.ttl("a"), 998)
        redis.set("a", "new")
        now[0] = 1001
        self.assertEqual(redis.dbsize(), 1)
        self.assertEqual(redis.get("a"), "new")
        self.assertEqual(redis.ttl("a"), -1)

    def test_memory_updates_without_enumerating_keys(self):
        now = [0]
        redis = MiniRedis(clock=lambda: now[0])
        redis.set("한", "글")
        redis.set("b", "")
        self.assertEqual(redis.used_memory(), 7)
        redis.expire("한", 1)
        redis.config_set_maxmemory(7)
        with self.assertRaises(OutOfMemoryError):
            redis.set("한", "12345")
        self.assertEqual(redis.ttl("한"), 1)
        self.assertEqual(redis.used_memory(), 7)
        redis.set("b", "xy")
        self.assertEqual(redis.info_memory(), [
            "used_memory:3", "maxmemory:7", "evicted_keys:1",
        ])
        self.assertIsNone(redis.get("한"))
        redis.expire("b", 1)
        now[0] = 1
        self.assertIsNone(redis.get("b"))
        self.assertEqual(redis.used_memory(), 0)

        redis.config_set_maxmemory(0)
        for index in range(100):
            redis.set(str(index), "x")
        redis.config_set_maxmemory(2)

        def unexpected_scan():
            self.fail("memory accounting enumerated all keys")

        redis._data.keys = unexpected_scan
        redis.set("z", "x")
        self.assertEqual(redis.evicted_keys(), 101)
        self.assertEqual(redis.used_memory(), 2)
        self.assertEqual(redis.delete("z"), 1)
        self.assertEqual(redis.used_memory(), 0)

    def test_quotes_and_backslashes_round_trip(self):
        redis = MiniRedis()
        key = r'key\"'
        value = r'a"b\c'
        redis.set(key, value)
        redis.subscribe(key)
        redis.publish(key, value)
        key_row = execute(redis, "KEYS")[0][0]
        self.assertEqual(tokenize(key_row), ["1.", key])
        quoted_key = key_row.split(" ", 1)[1]
        get_lines, _ = execute(redis, f"GET {quoted_key}")
        self.assertEqual(tokenize(get_lines[0]), [value])
        command = f"PUBSUB DRAIN {quoted_key}"
        self.assertEqual(
            tokenize(execute(redis, command)[0][0]),
            ["1.", "subscriber-1 <- " + value],
        )


class DataStructureRegressionTests(unittest.TestCase):
    def test_reject_foreign_and_detached_nodes(self):
        first = DoublyLinkedList()
        second = DoublyLinkedList()
        owned = first.insert_back("first")
        foreign = second.insert_front("second")
        detached = first.insert_front("removed")
        first.remove_node(detached)
        for node in (foreign, detached):
            with self.assertRaises(ValueError):
                first.remove_node(node)
            with self.assertRaises(ValueError):
                first.move_to_front(node)
        self.assertIs(first.head, owned)
        self.assertIs(first.tail, owned)
        self.assertEqual(first.size(), 1)
        self.assertEqual(second.to_list(), ["second"])

    def test_bst_sorted_walk_and_height(self):
        tree = BST()
        self.assertEqual(tree.height(), 0)
        for key in (8, 4, 12, 3, 10, 11):
            tree.insert(key)
        self.assertEqual(tree.height(), 4)
        self.assertTrue(tree.delete(8))
        self.assertEqual(tree.inorder_keys(), [3, 4, 10, 11, 12])
        self.assertEqual(tree.height(), 3)


if __name__ == "__main__":
    unittest.main()
