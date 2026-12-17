from timeparse import parse_time

assert parse_time("00:00") == 0
assert parse_time("01:30") == 90
assert parse_time("23:59") == 1439
for bad in ["24:00", "12:60", "-1:30", "abc", "12", "1:2:3", ""]:
    try:
        parse_time(bad)
    except ValueError:
        continue
    raise AssertionError(f"no ValueError for {bad!r}")
print("all tests passed")
