# Database queries and their output

Output after `python -m app day` with `MODEL=google_genai:gemini-3.5-flash-lite`, on the PostgreSQL 16 and MongoDB 8 containers in `docker-compose.yml`.

## PostgreSQL: `db/queries.sql`

```
 technician |        slot         | customer |    appliance    |        problem        |          landmark          |   status    |                                      reason                                      
------------+---------------------+----------+-----------------+-----------------------+----------------------------+-------------+----------------------------------------------------------------------------------
 Imran      | 09:00 AM - 11:00 AM | Kavya    | air conditioner | not cooling           |                            | confirmed   | Next on the waiting list who can make 9 to 11 AM, which was open
 Imran      | 11:00 AM - 01:00 PM | Farhan   | microwave       |                       |                            | needs_human | Possible danger reported: "There is a burning smell coming from the microwave"
 Imran      | 02:00 PM - 04:00 PM | Indu     | refrigerator    | fridge is not cooling | राम मंदिर                   | confirmed   | Confirmed for the booked time, 2 to 4 PM
 Imran      | 04:00 PM - 06:00 PM | Charu    | air conditioner | not cooling           | Lake Park                  | confirmed   | Moved to 4 to 6 PM because it was open (was 9 to 11 AM)
 Ravi       | 09:00 AM - 11:00 AM | Asha     | washing machine | not draining          | City Mall                  | confirmed   | Confirmed for the booked time, 9 to 11 AM
 Ravi       | 11:00 AM - 01:00 PM | Deepak   | water purifier  |                       |                            | needs_human | No exact, open time after 2 tries. Last said: "Whenever, maybe in the afternoon"
 Ravi       | 02:00 PM - 04:00 PM | Gauri    | dishwasher      | not draining          | opposite the Metro station | confirmed   | Confirmed for the booked time, 2 to 4 PM
 Sunita     | 09:00 AM - 11:00 AM | Bharat   | refrigerator    |                       |                            | needs_human | No answer after 2 calls, so the visit is unconfirmed
 Sunita     | 11:00 AM - 01:00 PM | Meena    | washing machine | not draining          |                            | confirmed   | Next on the waiting list who can make 11 AM to 1 PM, which was open
 Sunita     | 02:00 PM - 04:00 PM | Harish   | geyser          |                       |                            | needs_human | Asked for no more calls, so a person must settle the visit without phoning
 Sunita     | 04:00 PM - 06:00 PM | Esha     | washing machine | paani nahi nikal rahi | Shiv Mandir ke paas        | confirmed   | Moved to 4 to 6 PM because it was open (was 11 AM to 1 PM)
(11 rows)

 visit_date | technician_id | slot_id | count 
------------+---------------+---------+-------
(0 rows)

     call_id      |   kind    |                                 value                                  |   meaning    |          received_at          
------------------+-----------+------------------------------------------------------------------------+--------------+-------------------------------
 call-1-20261231  | key       | 7                                                                      | wrong_key    | 2026-12-30 15:23:15.836784+00
 call-1-20261231  | key       | 1                                                                      | confirm      | 2026-12-30 15:23:15.870958+00
 call-1-20261231  | text      | The washing machine is not draining, near City Mall, same time is fine | give_details | 2026-12-30 15:23:15.909694+00
 call-2-20261231  | no_answer |                                                                        | no_answer    | 2026-12-30 15:23:29.485946+00
 call-2-20261231  | no_answer |                                                                        | no_answer    | 2026-12-30 15:23:29.520211+00
 call-3-20261231  | key       | 1                                                                      | confirm      | 2026-12-30 15:23:29.593035+00
 call-3-20261231  | text      | Actually, I will not be home                                           | not_home     | 2026-12-30 15:23:29.630274+00
 call-3-20261231  | key       | 3                                                                      | reschedule   | 2026-12-30 15:23:30.880639+00
 call-3-20261231  | text      | 4 to 6 PM please. The AC is not cooling, near Lake Park                | give_details | 2026-12-30 15:23:30.925666+00
 call-4-20261231  | text      | Come sometime after lunch, maybe                                       | reschedule   | 2026-12-30 15:23:36.702578+00
 call-4-20261231  | text      | Whenever, maybe in the afternoon                                       | reschedule   | 2026-12-30 15:23:42.452215+00
 call-5-20261231  | key       | 3                                                                      | reschedule   | 2026-12-30 15:23:51.254556+00
 call-5-20261231  | text      | Mujhe dopahar 2 se 4 baje chahiye                                      | reschedule   | 2026-12-30 15:23:51.300167+00
 call-5-20261231  | text      | Theek hai, 4 se 6 baje                                                 | reschedule   | 2026-12-30 15:23:54.843576+00
 call-5-20261231  | text      | Machine paani nahi nikal rahi, Shiv Mandir ke paas                     | give_details | 2026-12-30 15:24:04.017346+00
 call-6-20261231  | key       | 1                                                                      | confirm      | 2026-12-30 15:24:10.937504+00
 call-6-20261231  | text      | There is a burning smell coming from the microwave                     | urgent       | 2026-12-30 15:24:10.983864+00
 call-7-20261231  | key       | 1                                                                      | confirm      | 2026-12-30 15:24:11.060663+00
 call-7-20261231  | text      | How much will the repair cost?                                         | question     | 2026-12-30 15:24:11.104057+00
 call-7-20261231  | text      | It is not draining, opposite the Metro station                         | give_details | 2026-12-30 15:24:21.038513+00
 call-8-20261231  | text      | Do not call me again                                                   | opt_out      | 2026-12-30 15:24:25.295596+00
 call-9-20261231  | key       | 1                                                                      | confirm      | 2026-12-30 15:24:25.378424+00
 call-9-20261231  | text      | विज़िट चार्ज कितना है?                                                    | question     | 2026-12-30 15:24:25.424409+00
 call-9-20261231  | text      | फ्रिज ठंडा नहीं कर रहा है, राम मंदिर के पास                                  | give_details | 2026-12-30 15:24:37.465904+00
 call-10-20261231 | key       | 2                                                                      | cancel       | 2026-12-30 15:24:44.026598+00
(25 rows)

```

## MongoDB: `db/queries_mongo.js`

```js
--- Cases sent to a human
{
  _id: 'call-6-20261231:visit',
  agent: 'decision',
  decision: 'needs_human',
  reason: 'Possible danger reported: "There is a burning smell coming from the microwave"',
  needs_human: true,
  priority: 1,
  resolved: false,
  model: 'google_genai:gemini-3.5-flash-lite',
  at: ISODate('2026-12-30T15:24:10.997Z'),
  visit_id: 6,
  call_id: 'call-6-20261231',
  customer: 'Farhan',
  last_words: 'There is a burning smell coming from the microwave',
  may_phone: true,
  details: {}
}
{
  _id: 'call-2-20261231:visit',
  agent: 'decision',
  decision: 'needs_human',
  reason: 'No answer after 2 calls, so the visit is unconfirmed',
  needs_human: true,
  priority: 0,
  resolved: false,
  model: 'google_genai:gemini-3.5-flash-lite',
  at: ISODate('2026-12-30T15:23:29.534Z'),
  visit_id: 2,
  call_id: 'call-2-20261231',
  customer: 'Bharat',
  last_words: '',
  may_phone: true,
  details: {}
}
{
  _id: 'call-4-20261231:visit',
  agent: 'decision',
  decision: 'needs_human',
  reason: 'No exact, open time after 2 tries. Last said: "Whenever, maybe in the afternoon"',
  needs_human: true,
  priority: 0,
  resolved: false,
  model: 'google_genai:gemini-3.5-flash-lite',
  at: ISODate('2026-12-30T15:23:51.192Z'),
  visit_id: 4,
  call_id: 'call-4-20261231',
  customer: 'Deepak',
  last_words: 'Whenever, maybe in the afternoon',
  may_phone: true,
  details: {
    preferred_time: 'Whenever, maybe in the afternoon'
  }
}
{
  _id: 'call-7-20261231:question:2',
  agent: 'faq',
  decision: 'needs_human',
  reason: 'The FAQ and price list do not have this answer',
  needs_human: true,
  priority: 0,
  resolved: false,
  model: 'google_genai:gemini-3.5-flash-lite',
  at: ISODate('2026-12-30T15:24:21.009Z'),
  visit_id: 7,
  call_id: 'call-7-20261231',
  customer: 'Gauri',
  question: 'How much will the repair cost?'
}
{
  _id: 'call-8-20261231:visit',
  agent: 'decision',
  decision: 'needs_human',
  reason: 'Asked for no more calls, so a person must settle the visit without phoning',
  needs_human: true,
  priority: 0,
  resolved: false,
  model: 'google_genai:gemini-3.5-flash-lite',
  at: ISODate('2026-12-30T15:24:25.312Z'),
  visit_id: 8,
  call_id: 'call-8-20261231',
  customer: 'Harish',
  last_words: 'Do not call me again',
  may_phone: false,
  details: {}
}
--- One saved call
{
  _id: 'call-5-20261231',
  visit_id: 5,
  customer: 'Esha',
  language: 'hinglish',
  outcome: 'rescheduled',
  details: {
    preferred_time: '4 se 6 baje',
    slot_id: 4,
    appliance_problem: 'paani nahi nikal rahi',
    address_landmark: 'Shiv Mandir ke paas'
  },
  turns: [
    {
      who: 'agent',
      text: "Namaste Esha, yeh FixRight Home Services ki automated call hai. Kal subah 11 se dopahar 1 baje aapke washing machine ki visit hai. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. Confirm ke liye 1, cancel ke liye 2, time badalne ke liye 3 dabayein."
    },
    {
      who: 'customer',
      kind: 'key',
      text: '3'
    },
    {
      who: 'agent',
      text: 'Zaroor, doosra time dekhte hain. Aapke washing machine mein kya problem hai? Aapke ghar ke paas kaunsa landmark hai? Kal kaunsa time theek rahega? Yeh time khaali hain: subah 9 se 11 baje, shaam 4 se 6 baje.'
    },
    {
      who: 'customer',
      kind: 'text',
      text: 'Mujhe dopahar 2 se 4 baje chahiye'
    },
    {
      who: 'agent',
      text: 'Sorry, dopahar 2 se 4 baje full hai. Yeh time khaali hain: subah 9 se 11 baje, shaam 4 se 6 baje. Kya yeh theek rahega?'
    },
    {
      who: 'customer',
      kind: 'text',
      text: 'Theek hai, 4 se 6 baje'
    },
    {
      who: 'agent',
      text: 'Aapke washing machine mein kya problem hai? Aapke ghar ke paas kaunsa landmark hai?'
    },
    {
      who: 'customer',
      kind: 'text',
      text: 'Machine paani nahi nikal rahi, Shiv Mandir ke paas'
    },
    {
      who: 'agent',
      text: 'Aapki visit kal shaam 4 se 6 baje ke liye confirm hai. Technician: Sunita. Maine note kiya: paani nahi nikal rahi, Shiv Mandir ke paas. Namaste.'
    }
  ]
}
--- One reply and its JSON
{
  _id: '10e47c576dec42a482a3e415035a3add',
  call_id: 'call-3-20261231',
  visit_id: 3,
  text: '4 to 6 PM please. The AC is not cooling, near Lake Park',
  json: {
    intent: 'give_details',
    appliance_problem: 'not cooling',
    address_landmark: 'Lake Park',
    preferred_time: '4 to 6 PM',
    question: null,
    language: 'en'
  },
  read_by: 'google_genai:gemini-3.5-flash-lite'
}
```
