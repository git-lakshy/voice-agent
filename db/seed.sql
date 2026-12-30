-- Mock data only. The names are invented and the phone numbers cannot be dialled.
-- {date} is replaced with tomorrow's date by app/db.py.

INSERT INTO slots VALUES
    (1, '09:00', '11:00'), (2, '11:00', '13:00'), (3, '14:00', '16:00'), (4, '16:00', '18:00');

INSERT INTO technicians VALUES (1, 'Ravi'), (2, 'Sunita'), (3, 'Imran');

INSERT INTO customers (id, name, phone, language) VALUES
    (1,  'Asha',    '+91-00000-00001', 'en'),
    (2,  'Bharat',  '+91-00000-00002', 'hi'),
    (3,  'Charu',   '+91-00000-00003', 'en'),
    (4,  'Deepak',  '+91-00000-00004', 'en'),
    (5,  'Esha',    '+91-00000-00005', 'hinglish'),
    (6,  'Farhan',  '+91-00000-00006', 'en'),
    (7,  'Gauri',   '+91-00000-00007', 'en'),
    (8,  'Harish',  '+91-00000-00008', 'en'),
    (9,  'Indu',    '+91-00000-00009', 'hi'),
    (10, 'Jatin',   '+91-00000-00010', 'hinglish'),
    (11, 'Kavya',   '+91-00000-00011', 'en'),
    (12, 'Lokesh',  '+91-00000-00012', 'hi'),
    (13, 'Meena',   '+91-00000-00013', 'hinglish'),
    (14, 'Naveen',  '+91-00000-00014', 'en');

INSERT INTO visits (id, customer_id, visit_date, appliance) VALUES
    (1,  1,  '{date}', 'washing machine'),
    (2,  2,  '{date}', 'refrigerator'),
    (3,  3,  '{date}', 'air conditioner'),
    (4,  4,  '{date}', 'water purifier'),
    (5,  5,  '{date}', 'washing machine'),
    (6,  6,  '{date}', 'microwave'),
    (7,  7,  '{date}', 'dishwasher'),
    (8,  8,  '{date}', 'geyser'),
    (9,  9,  '{date}', 'refrigerator'),
    (10, 10, '{date}', 'air conditioner');
ALTER TABLE visits ALTER COLUMN id RESTART WITH 11;

-- 3 technicians x 4 slots = 12 places. 10 are booked; only two 4 to 6 PM places are open.
INSERT INTO schedule (visit_date, technician_id, slot_id, visit_id) VALUES
    ('{date}', 1, 1, 1), ('{date}', 2, 1, 2), ('{date}', 3, 1, 3),
    ('{date}', 1, 2, 4), ('{date}', 2, 2, 5), ('{date}', 3, 2, 6),
    ('{date}', 1, 3, 7), ('{date}', 2, 3, 8), ('{date}', 3, 3, 9),
    ('{date}', 1, 4, 10);

-- Nobody waiting can do 4 to 6 PM, which is why they are still waiting.
INSERT INTO waiting_list (id, customer_id, appliance, problem, slot_ids, joined_at) VALUES
    (1, 11, 'air conditioner', 'not cooling',        '{1,2}',   now() - interval '4 days'),
    (2, 12, 'refrigerator',    'making a loud noise', '{3}',     now() - interval '3 days'),
    (3, 13, 'washing machine', 'not draining',       '{1,2,3}', now() - interval '2 days'),
    (4, 14, 'microwave',       'not heating',        '{2,3}',   now() - interval '1 day');
