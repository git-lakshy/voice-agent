-- Tomorrow's schedule by technician (the query the assignment asks for).
SELECT t.name AS technician,
       to_char(s.starts, 'HH12:MI AM') || ' - ' || to_char(s.ends, 'HH12:MI AM') AS slot,
       c.name AS customer, v.appliance, v.problem, v.landmark, v.status, v.reason
FROM technicians t
JOIN schedule  b ON b.technician_id = t.id
                AND b.visit_date = (now() AT TIME ZONE 'Asia/Kolkata')::date + 1
JOIN slots     s ON s.id = b.slot_id
JOIN visits    v ON v.id = b.visit_id
JOIN customers c ON c.id = v.customer_id
ORDER BY t.name, s.starts;

-- Proof that no technician slot is booked twice. Always returns 0 rows.
SELECT visit_date, technician_id, slot_id, count(*)
FROM schedule
GROUP BY visit_date, technician_id, slot_id
HAVING count(*) > 1;

-- Every response saved, including no answer and wrong key.
SELECT call_id, kind, value, meaning, received_at FROM call_responses ORDER BY received_at;
