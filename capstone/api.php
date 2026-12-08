<?php
session_start();
ini_set('display_errors', 1);
error_reporting(E_ALL);
// ---------- CONFIG: fill these in ----------
$OWLBOX_ID = 'OWL001';                    // the one owlbox for the prototype
date_default_timezone_set('America/Los_Angeles');   // keep the same as the machine that ran the Python script
// -------------------------------------------

require_once("hum_conn_no_login.php");

header('Content-Type: application/json');

$conn = hum_conn_no_login();
if (!$conn) {
    http_response_code(500);
    echo json_encode(['error' => 'Database connection failed']);
    exit;
}

function fetch_all($conn, $sql, $binds) {
    $stid = oci_parse($conn, $sql);
    foreach ($binds as $k => $v) {
        oci_bind_by_name($stid, ':' . $k, $binds[$k]);
    }
    oci_execute($stid);
    $rows = [];
    while ($r = oci_fetch_array($stid, OCI_ASSOC)) {
        $rows[] = $r;
    }
    oci_free_statement($stid);
    return $rows;
}

// Count videos with start_time in [start, end)
$COUNT_SQL = "
    SELECT COUNT(*) AS N
    FROM video
    WHERE owlbox_id = :owlbox_id
      AND start_time >= TO_TIMESTAMP(:start_ts, 'YYYY-MM-DD HH24:MI:SS')
      AND start_time <  TO_TIMESTAMP(:end_ts,   'YYYY-MM-DD HH24:MI:SS')";

// One row per calendar day for 7 days, zero-filled
$WEEK_SQL = "
    WITH days AS (
        SELECT TO_DATE(:week_start, 'YYYY-MM-DD') + LEVEL - 1 AS day
        FROM dual
        CONNECT BY LEVEL <= 7
    ),
    counts AS (
        SELECT TRUNC(start_time) AS day, COUNT(*) AS n
        FROM video
        WHERE owlbox_id = :owlbox_id
          AND start_time >= TO_DATE(:week_start, 'YYYY-MM-DD')
          AND start_time <  TO_DATE(:week_start, 'YYYY-MM-DD') + 7
        GROUP BY TRUNC(start_time)
    )
    SELECT TO_CHAR(d.day, 'YYYY-MM-DD') AS DAY, NVL(c.n, 0) AS N
    FROM days d
    LEFT JOIN counts c ON c.day = d.day
    ORDER BY d.day";

// One row per month for 12 months, zero-filled
$YEAR_SQL = "
    WITH months AS (
        SELECT ADD_MONTHS(TO_DATE(:year_start, 'YYYY-MM-DD'), LEVEL - 1) AS month
        FROM dual
        CONNECT BY LEVEL <= 12
    ),
    counts AS (
        SELECT TRUNC(start_time, 'MM') AS month, COUNT(*) AS n
        FROM video
        WHERE owlbox_id = :owlbox_id
          AND start_time >= TO_DATE(:year_start, 'YYYY-MM-DD')
          AND start_time <  ADD_MONTHS(TO_DATE(:year_start, 'YYYY-MM-DD'), 12)
        GROUP BY TRUNC(start_time, 'MM')
    )
    SELECT TO_CHAR(m.month, 'YYYY-MM-DD') AS MONTH, NVL(c.n, 0) AS N
    FROM months m
    LEFT JOIN counts c ON c.month = m.month
    ORDER BY m.month";

$action = $_GET['action'] ?? '';

if ($action === 'counts') {
    // Deliverables 1 and 2
    $now  = new DateTime('now');
    $noon = (clone $now)->setTime(12, 0, 0);
    if ($now < $noon) {
        $noon->modify('-1 day');            // most recent noon
    }
    $prev = (clone $noon)->modify('-1 day');
    $f = 'Y-m-d H:i:s';

    $since = fetch_all($conn, $COUNT_SQL, [
        'owlbox_id' => $OWLBOX_ID, 'start_ts' => $noon->format($f), 'end_ts' => $now->format($f)]);
    $before = fetch_all($conn, $COUNT_SQL, [
        'owlbox_id' => $OWLBOX_ID, 'start_ts' => $prev->format($f), 'end_ts' => $noon->format($f)]);

    $result = [
        'since_noon'            => (int)$since[0]['N'],
        'previous_noon_to_noon' => (int)$before[0]['N'],
    ];

    $which = $_GET['which'] ?? '';
    if ($which === '') {
        echo json_encode($result);                      // no "which": return both
    } elseif (array_key_exists($which, $result)) {
        echo json_encode([$which => $result[$which]]);  // return just the one asked for
    } else {
        http_response_code(400);
        echo json_encode(['error' => 'which must be since_noon or previous_noon_to_noon']);
    }

} elseif ($action === 'week') {
    // Deliverable 3
    $start = $_GET['start'] ?? date('Y-m-d', strtotime('monday this week'));
    if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $start)) {
        http_response_code(400);
        echo json_encode(['error' => 'start must be YYYY-MM-DD']);
        exit;
    }
    $rows = fetch_all($conn, $WEEK_SQL, ['owlbox_id' => $OWLBOX_ID, 'week_start' => $start]);
    echo json_encode([
        'labels' => array_map(fn($r) => date('D n/j', strtotime($r['DAY'])), $rows),
        'counts' => array_map(fn($r) => (int)$r['N'], $rows),
    ]);

} elseif ($action === 'year') {
    // Deliverable 4
    $year = $_GET['year'] ?? date('Y');
    if (!preg_match('/^[1-9]\d{3}$/', (string)$year)) {
        http_response_code(400);
        echo json_encode(['error' => 'year must be a 4-digit year']);
        exit;
    }
    $year = (int)$year;
    $rows = fetch_all($conn, $YEAR_SQL, ['owlbox_id' => $OWLBOX_ID, 'year_start' => "$year-01-01"]);
    echo json_encode([
        'labels' => array_map(fn($r) => date('M', strtotime($r['MONTH'])), $rows),
        'counts' => array_map(fn($r) => (int)$r['N'], $rows),
    ]);

}
elseif ($action === 'register')
{
    $data = json_decode(
        file_get_contents('php://input'),
        true
    );

    $firstName = trim($data['first_name'] ?? '');
    $lastName = trim($data['last_name'] ?? '');
    $email = trim($data['email'] ?? '');
    $password = $data['password'] ?? '';

    if (
        $firstName === '' ||
        $lastName === '' ||
        $email === '' ||
        $password === ''
    )
    {
        http_response_code(400);

        echo json_encode([
            'success' => false,
            'message' => 'Missing required fields'
        ]);

        exit;
    }

    $passwordHash =
        password_hash(
            $password,
            PASSWORD_DEFAULT
        );

    $sql = "
        INSERT INTO users
        (
            first_name,
            last_name,
            email,
            password_hash
        )
        VALUES
        (
            :first_name,
            :last_name,
            :email,
            :password_hash
        )
    ";

    $stid = oci_parse($conn, $sql);

    oci_bind_by_name(
        $stid,
        ':first_name',
        $firstName
    );

    oci_bind_by_name(
        $stid,
        ':last_name',
        $lastName
    );

    oci_bind_by_name(
        $stid,
        ':email',
        $email
    );

    oci_bind_by_name(
        $stid,
        ':password_hash',
        $passwordHash
    );

    if (oci_execute($stid))
    {
        echo json_encode([
            'success' => true
        ]);
    }
    else
    {
        echo json_encode([
            'success' => false,
            'message' => 'Registration failed'
        ]);
    }

    oci_free_statement($stid);
}
elseif ($action === 'login')
{
    $data = json_decode(
        file_get_contents('php://input'),
        true
    );

    $email = trim($data['email'] ?? '');
    $password = $data['password'] ?? '';

    $sql = "
        SELECT
            user_id,
            first_name,
            role,
            password_hash
        FROM users
        WHERE email = :email
    ";

    $stid = oci_parse($conn, $sql);

    oci_bind_by_name(
        $stid,
        ':email',
        $email
    );

    oci_execute($stid);

    $user = oci_fetch_assoc($stid);

    if (
        $user &&
        password_verify(
            $password,
            $user['PASSWORD_HASH']
        )
    )
    {
        $_SESSION['user_id']
            = $user['USER_ID'];

        $_SESSION['first_name']
            = $user['FIRST_NAME'];

        $_SESSION['role']
            = $user['ROLE'];

        echo json_encode([
            'success' => true,
            'role' => $user['ROLE']
        ]);
    }
    else
    {
        echo json_encode([
            'success' => false
        ]);
    }

    oci_free_statement($stid);
}
elseif ($action === 'checkLogin')
{
    echo json_encode([
        'loggedIn' => isset($_SESSION['user_id'])
    ]);
}
elseif ($action === 'profile')
{
    if (!isset($_SESSION['user_id']))
    {
        http_response_code(401);

        echo json_encode([
            'success' => false,
            'message' => 'Not logged in'
        ]);

        exit;
    }

    $sql = "
        SELECT
            first_name,
            last_name,
            email,
            role,
            created_at
        FROM users
        WHERE user_id = :user_id
    ";

    $stid = oci_parse($conn, $sql);

    $userId = $_SESSION['user_id'];

    oci_bind_by_name(
        $stid,
        ':user_id',
        $userId
    );

    oci_execute($stid);

    $user = oci_fetch_assoc($stid);

    echo json_encode([
        'success' => true,
        'user' => $user
    ]);

    oci_free_statement($stid);
}
elseif ($action === 'logout')
{
	session_destroy();
	echo json_encode(['success' => true]);
}
else
{
    http_response_code(400);
    echo json_encode([
        'error' => 'unknown action'
    ]);
}
