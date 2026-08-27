# NOTE: these utterances are synthesized via edge-tts, not self-recorded, since this
# environment has no microphone/human speaker available. See eval/README.md for what
# that means for the eval numbers and how to swap in real recordings.

VOICES = ["hi-IN-SwaraNeural", "hi-IN-MadhurNeural", "en-IN-NeerjaNeural", "en-IN-PrabhatNeural"]

UTTERANCES = [
    # -- check_appointment_status --------------------------------------------------
    {"text": "What is the status of my appointment, ID 1001?", "density": "low", "intent": "check_appointment_status", "tool_call": "check_appointment_status"},
    {"text": "Can you check appointment number 1002 for me please?", "density": "low", "intent": "check_appointment_status", "tool_call": "check_appointment_status"},
    {"text": "Mera appointment 1003 confirm hai kya?", "density": "low", "intent": "check_appointment_status", "tool_call": "check_appointment_status"},
    {"text": "Please tell me the status of appointment 1004.", "density": "low", "intent": "check_appointment_status", "tool_call": "check_appointment_status"},
    {"text": "Mera appointment 1001 hai, can you check the status please?", "density": "med", "intent": "check_appointment_status", "tool_call": "check_appointment_status"},
    {"text": "Can you check status, mera appointment number 1002 tha?", "density": "med", "intent": "check_appointment_status", "tool_call": "check_appointment_status"},
    {"text": "I need to know, appointment 1003 confirmed hai ya nahi?", "density": "med", "intent": "check_appointment_status", "tool_call": "check_appointment_status"},
    {"text": "Please check karo, appointment 1004 ka status kya hai?", "density": "med", "intent": "check_appointment_status", "tool_call": "check_appointment_status"},
    {"text": "Mera appointment status check karo please, 1001 number hai.", "density": "high", "intent": "check_appointment_status", "tool_call": "check_appointment_status"},
    {"text": "Kya aap bata sakte ho ki mera appointment 1002 confirm hua ya nahi?", "density": "high", "intent": "check_appointment_status", "tool_call": "check_appointment_status"},
    {"text": "Please batao, appointment 1003 ka status abhi kya chal raha hai?", "density": "high", "intent": "check_appointment_status", "tool_call": "check_appointment_status"},
    {"text": "Ek baar check kar do please, appointment 1004 confirmed hai kya abhi tak?", "density": "high", "intent": "check_appointment_status", "tool_call": "check_appointment_status"},

    # -- reschedule_appointment -------------------------------------------------------
    {"text": "I would like to reschedule appointment 1002 to September 20th.", "density": "low", "intent": "reschedule_appointment", "tool_call": "reschedule_appointment"},
    {"text": "Please move my appointment 1003 to 3 PM tomorrow.", "density": "low", "intent": "reschedule_appointment", "tool_call": "reschedule_appointment"},
    {"text": "Mujhe apna appointment 1004 next week ke liye chahiye.", "density": "low", "intent": "reschedule_appointment", "tool_call": "reschedule_appointment"},
    {"text": "Can you reschedule appointment 1005 to next Monday please?", "density": "low", "intent": "reschedule_appointment", "tool_call": "reschedule_appointment"},
    {"text": "I want to reschedule, appointment 1002 ko next week kar dijiye.", "density": "med", "intent": "reschedule_appointment", "tool_call": "reschedule_appointment"},
    {"text": "Please reschedule appointment 1003, mujhe Monday ko chahiye.", "density": "med", "intent": "reschedule_appointment", "tool_call": "reschedule_appointment"},
    {"text": "Mujhe apna appointment 1004 ka time change karna hai, 4 baje kar do.", "density": "med", "intent": "reschedule_appointment", "tool_call": "reschedule_appointment"},
    {"text": "Can you move it, appointment 1005 ko 10 baje kar dijiye please?", "density": "med", "intent": "reschedule_appointment", "tool_call": "reschedule_appointment"},
    {"text": "Aap appointment 1002 ko reschedule kar sakte ho kya, next Tuesday ko?", "density": "high", "intent": "reschedule_appointment", "tool_call": "reschedule_appointment"},
    {"text": "Please appointment 1003 ka time change kar do, mujhe 2 baje chahiye.", "density": "high", "intent": "reschedule_appointment", "tool_call": "reschedule_appointment"},
    {"text": "Ek minute, mujhe apna appointment 1004 reschedule karna hai kal ke liye.", "density": "high", "intent": "reschedule_appointment", "tool_call": "reschedule_appointment"},
    {"text": "Kya aap mera appointment 1005 shift kar sakte ho, Friday subah ke liye?", "density": "high", "intent": "reschedule_appointment", "tool_call": "reschedule_appointment"},

    # -- cancel_appointment (high risk -> stub escalation, no tool call) --------------
    {"text": "I want to cancel appointment 1001.", "density": "low", "intent": "cancel_appointment", "tool_call": None},
    {"text": "Please cancel my appointment number 1003.", "density": "low", "intent": "cancel_appointment", "tool_call": None},
    {"text": "Mujhe apna appointment cancel karna hai, number 1004.", "density": "low", "intent": "cancel_appointment", "tool_call": None},
    {"text": "Can you cancel appointment 1005 for me please?", "density": "low", "intent": "cancel_appointment", "tool_call": None},
    {"text": "Appointment 1001 cancel karna hai, is that possible right now?", "density": "med", "intent": "cancel_appointment", "tool_call": None},
    {"text": "Cancel kar do please, appointment number 1002.", "density": "med", "intent": "cancel_appointment", "tool_call": None},
    {"text": "I need to cancel, mera appointment 1003 wala.", "density": "med", "intent": "cancel_appointment", "tool_call": None},
    {"text": "Please cancel it, appointment 1004 ab nahi chahiye mujhe.", "density": "med", "intent": "cancel_appointment", "tool_call": None},
    {"text": "Main apna appointment cancel karna chahta hoon, 1001 wala, abhi please.", "density": "high", "intent": "cancel_appointment", "tool_call": None},
    {"text": "Please cancel kar do mera appointment, 1002 number, kyunki main nahi aa sakta.", "density": "high", "intent": "cancel_appointment", "tool_call": None},
    {"text": "Aap mera appointment 1003 turant cancel kar sakte ho kya, please?", "density": "high", "intent": "cancel_appointment", "tool_call": None},
    {"text": "Ek kaam karo, mera appointment 1004 cancel kar do abhi ke abhi.", "density": "high", "intent": "cancel_appointment", "tool_call": None},

    # -- general_query ------------------------------------------------------------
    {"text": "What services does the clinic provide?", "density": "low", "intent": "general_query", "tool_call": None},
    {"text": "Can you tell me your working hours?", "density": "low", "intent": "general_query", "tool_call": None},
    {"text": "Aap log Saturday ko open rehte ho kya?", "density": "low", "intent": "general_query", "tool_call": None},
    {"text": "What is your clinic's address?", "density": "low", "intent": "general_query", "tool_call": None},
    {"text": "Aap log kaunsi services provide karte ho, thoda batao please?", "density": "med", "intent": "general_query", "tool_call": None},
    {"text": "I need help, aap log kis time tak khula rehte ho?", "density": "med", "intent": "general_query", "tool_call": None},
    {"text": "Can you tell me, Sunday ko clinic khula rehta hai kya?", "density": "med", "intent": "general_query", "tool_call": None},
    {"text": "Mujhe janna hai, parking available hai kya clinic mein?", "density": "med", "intent": "general_query", "tool_call": None},
    {"text": "Aap log kaunsi services provide karte ho, jaldi se batao please?", "density": "high", "intent": "general_query", "tool_call": None},
    {"text": "Kya aap bata sakte ho ki clinic Sunday ko khula rehta hai kya?", "density": "high", "intent": "general_query", "tool_call": None},
    {"text": "Ek baat batao, parking ki facility hai kya yahan par clinic mein?", "density": "high", "intent": "general_query", "tool_call": None},
    {"text": "Please jaldi batao, aap logon ka lunch break kab hota hai?", "density": "high", "intent": "general_query", "tool_call": None},
]
