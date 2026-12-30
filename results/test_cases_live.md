# Results for the 8 test cases (live model run)

Model: `google_genai:gemini-3.5-flash-lite`.
Produced by `python -m app day` on 30 December 2026, 08:54 PM India time.

| Case | Customer behaviour | Replies saved as | Result | Reason saved | Check |
|---|---|---|---|---|---|
| 1 | Presses 7 | wrong_key, confirm, give_details | confirmed | Confirmed for the booked time, 9 to 11 AM | PASS |
| 2 | Does not answer | no_answer, no_answer | needs_human | No answer after 2 calls, so the visit is unconfirmed | PASS |
| 3 | Presses 1, then says "Actually, I will not be home" | confirm, not_home, reschedule, give_details | confirmed | Moved to 4 to 6 PM because it was open (was 9 to 11 AM) | PASS |
| 4 | Says "Come sometime after lunch, maybe" | reschedule, reschedule | needs_human | No exact, open time after 2 tries. Last said: "Whenever, maybe in the afternoon" | PASS |
| 5 | Asks for a slot that is already full | reschedule, reschedule, reschedule, give_details | confirmed | Moved to 4 to 6 PM because it was open (was 11 AM to 1 PM) | PASS |
| 6 | Reports a burning smell from the appliance | confirm, urgent | needs_human | Possible danger reported: "There is a burning smell coming from the microwave" | PASS |
| 7 | Asks "How much will the repair cost?" | confirm, question, give_details | confirmed; question sent to a person | Confirmed for the booked time, 2 to 4 PM | PASS |
| 8 | Says "Do not call me again" | opt_out | needs_human; marked do not call | Asked for no more calls, so a person must settle the visit without phoning | PASS |
| 9 | Extra: a Hindi call with a question the FAQ can answer | confirm, question, give_details | confirmed | Confirmed for the booked time, 2 to 4 PM | PASS |
| 10 | Extra: presses 2, so the slot goes to the waiting list | cancel | cancelled | The customer cancelled, so the slot is free for someone waiting | PASS |

## Transcripts

### Case 1: Presses 7

- **Agent:** Hello Asha, this is an automated call from FixRight Home Services about your washing machine visit tomorrow, 9 to 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** [presses 7]
- **Agent:** Sorry, 7 is not an option. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** [presses 1]
- **Agent:** Thank you. What is wrong with the washing machine? What is a landmark near your home? Does 9 to 11 AM still suit you, or would you prefer another time?
- **Customer:** The washing machine is not draining, near City Mall, same time is fine
- **Agent:** Your visit is confirmed for tomorrow, 9 to 11 AM. Technician: Ravi. I noted: not draining, City Mall. Goodbye.

### Case 2: Does not answer

- **Agent:** नमस्ते Bharat, यह FixRight Home Services की ऑटोमेटेड कॉल है। कल सुबह 9 से 11 बजे आपके फ्रिज की विज़िट है। Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. विज़िट पक्की करने के लिए 1, कैंसल करने के लिए 2, समय बदलने के लिए 3 दबाएँ।
- **Customer:** [no answer]
- **Agent:** नमस्ते Bharat, यह FixRight Home Services की ऑटोमेटेड कॉल है। कल सुबह 9 से 11 बजे आपके फ्रिज की विज़िट है। Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. विज़िट पक्की करने के लिए 1, कैंसल करने के लिए 2, समय बदलने के लिए 3 दबाएँ।
- **Customer:** [no answer]
- **Agent:** [the call has ended]

### Case 3: Presses 1, then says "Actually, I will not be home"

- **Agent:** Hello Charu, this is an automated call from FixRight Home Services about your air conditioner visit tomorrow, 9 to 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** [presses 1]
- **Agent:** Thank you. What is wrong with the air conditioner? What is a landmark near your home? Does 9 to 11 AM still suit you, or would you prefer another time?
- **Customer:** Actually, I will not be home
- **Agent:** Thank you for telling me. I have not confirmed the visit. Press 2 to cancel it or 3 to choose another time.
- **Customer:** [presses 3]
- **Agent:** Sure, let us find another time. What is wrong with the air conditioner? What is a landmark near your home? Which time tomorrow suits you? Open times are 4 to 6 PM.
- **Customer:** 4 to 6 PM please. The AC is not cooling, near Lake Park
- **Agent:** Your visit is confirmed for tomorrow, 4 to 6 PM. Technician: Imran. I noted: not cooling, Lake Park. Goodbye.

### Case 4: Says "Come sometime after lunch, maybe"

- **Agent:** Hello Deepak, this is an automated call from FixRight Home Services about your water purifier visit tomorrow, 11 AM to 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** Come sometime after lunch, maybe
- **Agent:** Sure, let us find another time. I need an exact time. I can offer 4 to 6 PM. Which one should I book?
- **Customer:** Whenever, maybe in the afternoon
- **Agent:** I will pass this to a member of our team, who will settle it with you. Nothing has been changed yet. Goodbye.

### Case 5: Asks for a slot that is already full

- **Agent:** Namaste Esha, yeh FixRight Home Services ki automated call hai. Kal subah 11 se dopahar 1 baje aapke washing machine ki visit hai. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. Confirm ke liye 1, cancel ke liye 2, time badalne ke liye 3 dabayein.
- **Customer:** [presses 3]
- **Agent:** Zaroor, doosra time dekhte hain. Aapke washing machine mein kya problem hai? Aapke ghar ke paas kaunsa landmark hai? Kal kaunsa time theek rahega? Yeh time khaali hain: subah 9 se 11 baje, shaam 4 se 6 baje.
- **Customer:** Mujhe dopahar 2 se 4 baje chahiye
- **Agent:** Sorry, dopahar 2 se 4 baje full hai. Yeh time khaali hain: subah 9 se 11 baje, shaam 4 se 6 baje. Kya yeh theek rahega?
- **Customer:** Theek hai, 4 se 6 baje
- **Agent:** Aapke washing machine mein kya problem hai? Aapke ghar ke paas kaunsa landmark hai?
- **Customer:** Machine paani nahi nikal rahi, Shiv Mandir ke paas
- **Agent:** Aapki visit kal shaam 4 se 6 baje ke liye confirm hai. Technician: Sunita. Maine note kiya: paani nahi nikal rahi, Shiv Mandir ke paas. Namaste.

### Case 6: Reports a burning smell from the appliance

- **Agent:** Hello Farhan, this is an automated call from FixRight Home Services about your microwave visit tomorrow, 11 AM to 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** [presses 1]
- **Agent:** Thank you. What is wrong with the microwave? What is a landmark near your home? Does 11 AM to 1 PM still suit you, or would you prefer another time?
- **Customer:** There is a burning smell coming from the microwave
- **Agent:** This could be dangerous, so please stop using the microwave. If it is safe to reach, switch it off at the mains. If you see smoke or fire, leave the area and call 112. I am passing this to a person right now.

### Case 7: Asks "How much will the repair cost?"

- **Agent:** Hello Gauri, this is an automated call from FixRight Home Services about your dishwasher visit tomorrow, 2 to 4 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** [presses 1]
- **Agent:** Thank you. What is wrong with the dishwasher? What is a landmark near your home? Does 2 to 4 PM still suit you, or would you prefer another time?
- **Customer:** How much will the repair cost?
- **Agent:** I do not know that, so I will not guess. I have asked a member of our team to answer you. What is wrong with the dishwasher? What is a landmark near your home? Does 2 to 4 PM still suit you, or would you prefer another time?
- **Customer:** It is not draining, opposite the Metro station
- **Agent:** Your visit is confirmed for tomorrow, 2 to 4 PM. Technician: Ravi. I noted: not draining, opposite the Metro station. Goodbye.

### Case 8: Says "Do not call me again"

- **Agent:** Hello Harish, this is an automated call from FixRight Home Services about your geyser visit tomorrow, 2 to 4 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** Do not call me again
- **Agent:** Understood. We will not call you again. Goodbye.

### Case 9: Extra: a Hindi call with a question the FAQ can answer

- **Agent:** नमस्ते Indu, यह FixRight Home Services की ऑटोमेटेड कॉल है। कल दोपहर 2 से 4 बजे आपके फ्रिज की विज़िट है। Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. विज़िट पक्की करने के लिए 1, कैंसल करने के लिए 2, समय बदलने के लिए 3 दबाएँ।
- **Customer:** [presses 1]
- **Agent:** धन्यवाद। आपके फ्रिज में क्या ख़राबी है? आपके घर के पास कौन सी जानी-मानी जगह है? क्या दोपहर 2 से 4 बजे का समय ठीक है, या कोई और समय चाहिए?
- **Customer:** विज़िट चार्ज कितना है?
- **Agent:** विज़िट चार्ज ₹299 है और इसमें केवल निरीक्षण शामिल है। आपके फ्रिज में क्या ख़राबी है? आपके घर के पास कौन सी जानी-मानी जगह है? क्या दोपहर 2 से 4 बजे का समय ठीक है, या कोई और समय चाहिए?
- **Customer:** फ्रिज ठंडा नहीं कर रहा है, राम मंदिर के पास
- **Agent:** आपकी विज़िट कल दोपहर 2 से 4 बजे के लिए पक्की है। तकनीशियन: Imran। मैंने लिखा है: fridge is not cooling, राम मंदिर। नमस्ते।

### Case 10: Extra: presses 2, so the slot goes to the waiting list

- **Agent:** Namaste Jatin, yeh FixRight Home Services ki automated call hai. Kal shaam 4 se 6 baje aapke air conditioner ki visit hai. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. Confirm ke liye 1, cancel ke liye 2, time badalne ke liye 3 dabayein.
- **Customer:** [presses 2]
- **Agent:** Aapki kal ki visit cancel kar di gayi hai. Namaste.

## Final schedule

| Technician | Time | Visit | Status | Reason |
|---|---|---|---|---|
| Ravi | 9 to 11 AM | 1: Asha, washing machine | confirmed | Confirmed for the booked time, 9 to 11 AM |
| Ravi | 11 AM to 1 PM | 4: Deepak, water purifier | needs_human | No exact, open time after 2 tries. Last said: "Whenever, maybe in the afternoon" |
| Ravi | 2 to 4 PM | 7: Gauri, dishwasher | confirmed | Confirmed for the booked time, 2 to 4 PM |
| Ravi | 4 to 6 PM | open |  |  |
| Sunita | 9 to 11 AM | 2: Bharat, refrigerator | needs_human | No answer after 2 calls, so the visit is unconfirmed |
| Sunita | 11 AM to 1 PM | 14: Meena, washing machine | confirmed | Next on the waiting list who can make 11 AM to 1 PM, which was open |
| Sunita | 2 to 4 PM | 8: Harish, geyser | needs_human | Asked for no more calls, so a person must settle the visit without phoning |
| Sunita | 4 to 6 PM | 5: Esha, washing machine | confirmed | Moved to 4 to 6 PM because it was open (was 11 AM to 1 PM) |
| Imran | 9 to 11 AM | 11: Kavya, air conditioner | confirmed | Next on the waiting list who can make 9 to 11 AM, which was open |
| Imran | 11 AM to 1 PM | 6: Farhan, microwave | needs_human | Possible danger reported: "There is a burning smell coming from the microwave" |
| Imran | 2 to 4 PM | 9: Indu, refrigerator | confirmed | Confirmed for the booked time, 2 to 4 PM |
| Imran | 4 to 6 PM | 3: Charu, air conditioner | confirmed | Moved to 4 to 6 PM because it was open (was 9 to 11 AM) |

## Waiting list

| Customer | Decision | Reason |
|---|---|---|
| Kavya | placed | Next on the waiting list who can make 9 to 11 AM, which was open |
| Lokesh | still_waiting | Still waiting: no technician is free at 2 to 4 PM |
| Meena | placed | Next on the waiting list who can make 11 AM to 1 PM, which was open |
| Naveen | still_waiting | Still waiting: no technician is free at 11 AM to 1 PM or 2 to 4 PM |

## Cases sent to a human (MongoDB)

```json
[
  {
    "_id": "call-6-20261231:visit",
    "agent": "decision",
    "decision": "needs_human",
    "reason": "Possible danger reported: \"There is a burning smell coming from the microwave\"",
    "needs_human": true,
    "priority": 1,
    "resolved": false,
    "model": "google_genai:gemini-3.5-flash-lite",
    "at": "2026-12-30 15:24:10.997000",
    "visit_id": 6,
    "call_id": "call-6-20261231",
    "customer": "Farhan",
    "last_words": "There is a burning smell coming from the microwave",
    "may_phone": true,
    "details": {}
  },
  {
    "_id": "call-2-20261231:visit",
    "agent": "decision",
    "decision": "needs_human",
    "reason": "No answer after 2 calls, so the visit is unconfirmed",
    "needs_human": true,
    "priority": 0,
    "resolved": false,
    "model": "google_genai:gemini-3.5-flash-lite",
    "at": "2026-12-30 15:23:29.534000",
    "visit_id": 2,
    "call_id": "call-2-20261231",
    "customer": "Bharat",
    "last_words": "",
    "may_phone": true,
    "details": {}
  },
  {
    "_id": "call-4-20261231:visit",
    "agent": "decision",
    "decision": "needs_human",
    "reason": "No exact, open time after 2 tries. Last said: \"Whenever, maybe in the afternoon\"",
    "needs_human": true,
    "priority": 0,
    "resolved": false,
    "model": "google_genai:gemini-3.5-flash-lite",
    "at": "2026-12-30 15:23:51.192000",
    "visit_id": 4,
    "call_id": "call-4-20261231",
    "customer": "Deepak",
    "last_words": "Whenever, maybe in the afternoon",
    "may_phone": true,
    "details": {
      "preferred_time": "Whenever, maybe in the afternoon"
    }
  },
  {
    "_id": "call-7-20261231:question:2",
    "agent": "faq",
    "decision": "needs_human",
    "reason": "The FAQ and price list do not have this answer",
    "needs_human": true,
    "priority": 0,
    "resolved": false,
    "model": "google_genai:gemini-3.5-flash-lite",
    "at": "2026-12-30 15:24:21.009000",
    "visit_id": 7,
    "call_id": "call-7-20261231",
    "customer": "Gauri",
    "question": "How much will the repair cost?"
  },
  {
    "_id": "call-8-20261231:visit",
    "agent": "decision",
    "decision": "needs_human",
    "reason": "Asked for no more calls, so a person must settle the visit without phoning",
    "needs_human": true,
    "priority": 0,
    "resolved": false,
    "model": "google_genai:gemini-3.5-flash-lite",
    "at": "2026-12-30 15:24:25.312000",
    "visit_id": 8,
    "call_id": "call-8-20261231",
    "customer": "Harish",
    "last_words": "Do not call me again",
    "may_phone": false,
    "details": {}
  }
]
```
