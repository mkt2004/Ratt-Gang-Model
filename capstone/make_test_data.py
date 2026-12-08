import random
from datetime import datetime, timedelta

random.seed(42)
out = []

def q(s):
    return "'" + str(s).replace("'", "''") + "'"

def ts(dt):
    return f"TIMESTAMP '{dt:%Y-%m-%d %H:%M:%S}'"

USER_EMAIL = "alice@test.com"
FARM_ID = "FARM01"
OWLBOX_ID = "OWL001"

# One user, one farm, one owlbox, all linked together
out.append(f"INSERT INTO users (first_name, last_name, email) "
           f"VALUES ('Alice', 'Test', {q(USER_EMAIL)});")
out.append(f"INSERT INTO farm (farm_id, zip) VALUES ({q(FARM_ID)}, '93546');")
out.append(f"INSERT INTO owlbox (owlbox_id, farm_id, install_date) "
           f"VALUES ({q(OWLBOX_ID)}, {q(FARM_ID)}, SYSDATE - 500);")
out.append(f"INSERT INTO user_farm (user_id, farm_id) "
           f"SELECT user_id, {q(FARM_ID)} FROM users WHERE email = {q(USER_EMAIL)};")

# Videos
now = datetime.now().replace(microsecond=0)
today = now.replace(hour=0, minute=0, second=0)
noon_today = today.replace(hour=12)
n = 0

def add(t):
    global n
    n += 1
    vid = f"V{n:08d}"
    end = t + timedelta(seconds=random.randint(10, 90))
    out.append(f"INSERT INTO video (video_id, date_start, start_time, end_time, owlbox_id, file_path) "
               f"VALUES ({q(vid)}, DATE '{t:%Y-%m-%d}', {ts(t)}, {ts(end)}, {q(OWLBOX_ID)}, "
               f"{q(f'/videos/{OWLBOX_ID}/{t:%Y%m%d}/{vid}.mp4')});")

for d in range(400):  # ~13 months of history
    day = today - timedelta(days=d)
    for _ in range(random.randint(0, 25)):  # some days will be empty
        add(day + timedelta(seconds=random.randint(0, 86399)))

# Edge cases right around the noon boundaries
for t in (noon_today - timedelta(seconds=1), noon_today,
          noon_today - timedelta(days=1, seconds=1), noon_today - timedelta(days=1)):
    if t <= now:
        add(t)

out.append("COMMIT;")

with open("test_data.sql", "w") as f:
    f.write("\n".join(out))
print(f"Wrote {len(out)} statements to test_data.sql")
