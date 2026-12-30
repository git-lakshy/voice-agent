"""Everything the agent says, in three languages.

These are fixed texts, not model output, so safety advice, bookings and
promises are always worded the way we approved them. Only answers to customer
questions come from the model, and those are checked against the FAQ.
"""

MENU = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."

TEXTS = {
    "greeting": {
        "en": "Hello {name}, this is an automated call from FixRight Home Services about your {appliance} visit tomorrow, {time}. " + MENU,
        "hi": "नमस्ते {name}, यह FixRight Home Services की ऑटोमेटेड कॉल है। कल {time} आपके {appliance} की विज़िट है। " + MENU + " विज़िट पक्की करने के लिए 1, कैंसल करने के लिए 2, समय बदलने के लिए 3 दबाएँ।",
        "hinglish": "Namaste {name}, yeh FixRight Home Services ki automated call hai. Kal {time} aapke {appliance} ki visit hai. " + MENU + " Confirm ke liye 1, cancel ke liye 2, time badalne ke liye 3 dabayein.",
    },
    "menu": {
        "en": MENU,
        "hi": "विज़िट पक्की करने के लिए 1, कैंसल करने के लिए 2, समय बदलने के लिए 3 दबाएँ।",
        "hinglish": "Confirm ke liye 1, cancel ke liye 2, time badalne ke liye 3 dabayein.",
    },
    "wrong_key": {
        "en": "Sorry, {pressed} is not an option.",
        "hi": "माफ़ कीजिए, {pressed} कोई विकल्प नहीं है।",
        "hinglish": "Sorry, {pressed} koi option nahi hai.",
    },
    "unclear": {
        "en": "Sorry, I did not understand that.",
        "hi": "माफ़ कीजिए, मैं समझ नहीं पाया।",
        "hinglish": "Sorry, main samajh nahi paaya.",
    },
    "confirm_ack": {
        "en": "Thank you.",
        "hi": "धन्यवाद।",
        "hinglish": "Dhanyavaad.",
    },
    "reschedule_ack": {
        "en": "Sure, let us find another time.",
        "hi": "ज़रूर, दूसरा समय देखते हैं।",
        "hinglish": "Zaroor, doosra time dekhte hain.",
    },
    "check_cancel": {
        "en": "Do you want to cancel tomorrow's visit? Press 2 to cancel it or 1 to keep it.",
        "hi": "क्या आप कल की विज़िट कैंसल करना चाहते हैं? कैंसल करने के लिए 2, रखने के लिए 1 दबाएँ।",
        "hinglish": "Kya aap kal ki visit cancel karna chahte hain? Cancel ke liye 2, rakhne ke liye 1 dabayein.",
    },
    "not_home": {
        "en": "Thank you for telling me. I have not confirmed the visit. Press 2 to cancel it or 3 to choose another time.",
        "hi": "बताने के लिए धन्यवाद। मैंने विज़िट पक्की नहीं की है। कैंसल करने के लिए 2, दूसरा समय चुनने के लिए 3 दबाएँ।",
        "hinglish": "Batane ke liye dhanyavaad. Maine visit confirm nahi ki hai. Cancel ke liye 2, doosra time chunne ke liye 3 dabayein.",
    },
    "ask_problem": {
        "en": "What is wrong with the {appliance}?",
        "hi": "आपके {appliance} में क्या ख़राबी है?",
        "hinglish": "Aapke {appliance} mein kya problem hai?",
    },
    "ask_landmark": {
        "en": "What is a landmark near your home?",
        "hi": "आपके घर के पास कौन सी जानी-मानी जगह है?",
        "hinglish": "Aapke ghar ke paas kaunsa landmark hai?",
    },
    "ask_new_time": {
        "en": "Which time tomorrow suits you? Open times are {options}.",
        "hi": "कल कौन सा समय ठीक रहेगा? ये समय ख़ाली हैं: {options}।",
        "hinglish": "Kal kaunsa time theek rahega? Yeh time khaali hain: {options}.",
    },
    "ask_same_time": {
        "en": "Does {time} still suit you, or would you prefer another time?",
        "hi": "क्या {time} का समय ठीक है, या कोई और समय चाहिए?",
        "hinglish": "Kya {time} theek hai, ya koi aur time chahiye?",
    },
    "time_vague": {
        "en": "I need an exact time. I can offer {options}. Which one should I book?",
        "hi": "मुझे सही समय चाहिए। ये समय ख़ाली हैं: {options}। कौन सा बुक करूँ?",
        "hinglish": "Mujhe exact time chahiye. Yeh time khaali hain: {options}. Kaunsa book karun?",
    },
    "time_full": {
        "en": "Sorry, {time} is full. I can offer {options}. Would you like that?",
        "hi": "माफ़ कीजिए, {time} का समय भर चुका है। ये समय ख़ाली हैं: {options}। क्या यह ठीक रहेगा?",
        "hinglish": "Sorry, {time} full hai. Yeh time khaali hain: {options}. Kya yeh theek rahega?",
    },
    "confirmed": {
        "en": "Your visit is confirmed for tomorrow, {time}. Technician: {technician}.",
        "hi": "आपकी विज़िट कल {time} के लिए पक्की है। तकनीशियन: {technician}।",
        "hinglish": "Aapki visit kal {time} ke liye confirm hai. Technician: {technician}.",
    },
    "read_back": {
        "en": "I noted: {details}. Goodbye.",
        "hi": "मैंने लिखा है: {details}। नमस्ते।",
        "hinglish": "Maine note kiya: {details}. Namaste.",
    },
    "cancelled": {
        "en": "Your visit for tomorrow is cancelled. Goodbye.",
        "hi": "आपकी कल की विज़िट कैंसल कर दी गई है। नमस्ते।",
        "hinglish": "Aapki kal ki visit cancel kar di gayi hai. Namaste.",
    },
    "urgent": {
        "en": "This could be dangerous, so please stop using the {appliance}. If it is safe to reach, switch it off at the mains. If you see smoke or fire, leave the area and call 112. I am passing this to a person right now.",
        "hi": "यह ख़तरनाक हो सकता है, इसलिए {appliance} का इस्तेमाल बंद कर दें। अगर सुरक्षित हो तो मेन स्विच से बंद करें। धुआँ या आग दिखे तो वहाँ से हट जाएँ और 112 पर कॉल करें। मैं यह तुरंत एक व्यक्ति को दे रहा हूँ।",
        "hinglish": "Yeh khatarnak ho sakta hai, isliye {appliance} ka istemaal band kar dein. Agar safe ho to main switch se band karein. Dhuan ya aag dikhe to wahan se hat jaayein aur 112 par call karein. Main yeh turant ek insaan ko de raha hoon.",
    },
    "opted_out": {
        "en": "Understood. We will not call you again. Goodbye.",
        "hi": "समझ गया। हम आपको दोबारा कॉल नहीं करेंगे। नमस्ते।",
        "hinglish": "Samajh gaya. Hum aapko dobara call nahi karenge. Namaste.",
    },
    "handoff": {
        "en": "I will pass this to a member of our team, who will settle it with you. Nothing has been changed yet. Goodbye.",
        "hi": "मैं यह हमारी टीम के एक सदस्य को दे रहा हूँ, जो आपसे बात करके इसे तय करेंगे। अभी कुछ बदला नहीं गया है। नमस्ते।",
        "hinglish": "Main yeh hamari team ke ek member ko de raha hoon, jo aapse baat karke ise tay karenge. Abhi kuch badla nahi gaya hai. Namaste.",
    },
    "unknown_answer": {
        "en": "I do not know that, so I will not guess. I have asked a member of our team to answer you.",
        "hi": "मुझे इसकी जानकारी नहीं है, इसलिए मैं अंदाज़ा नहीं लगाऊँगा। मैंने हमारी टीम के एक सदस्य को आपको जवाब देने के लिए कहा है।",
        "hinglish": "Mujhe iski jaankari nahi hai, isliye main guess nahi karunga. Maine team ke ek member ko aapko jawab dene ke liye kaha hai.",
    },
    "system_error": {
        "en": "Sorry, something went wrong on our side. Your visit has not been confirmed on this call. A member of our team will take over. Goodbye.",
        "hi": "माफ़ कीजिए, हमारी तरफ़ कुछ गड़बड़ हो गई है। इस कॉल पर आपकी विज़िट पक्की नहीं हुई है। हमारी टीम का एक सदस्य इसे देखेगा। नमस्ते।",
        "hinglish": "Sorry, hamari taraf kuch gadbad ho gayi hai. Is call par aapki visit confirm nahi hui hai. Hamari team ka ek member ise dekhega. Namaste.",
    },
}

APPLIANCES_HI = {
    "washing machine": "वॉशिंग मशीन", "refrigerator": "फ्रिज", "air conditioner": "एसी",
    "water purifier": "वॉटर प्यूरीफ़ायर", "microwave": "माइक्रोवेव", "dishwasher": "डिशवॉशर", "geyser": "गीज़र",
}


def say(key: str, language: str, **values) -> str:
    if language == "hi" and "appliance" in values:
        values["appliance"] = APPLIANCES_HI.get(values["appliance"], values["appliance"])
    return TEXTS[key][language].format(**values)
