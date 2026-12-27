import re

TEXT={
'en':{'open':'Hello {name}! Your delivery attempt for order {awb} was unsuccessful ({reason}). Would you like to reschedule, correct your address, or switch to prepaid?','ask_slot':'Please share a delivery date (within the next 3 days) and slot: morning, afternoon or evening.','ask_address':'Please share your street address, city and 6-digit pincode.','ask_landmark':'Please share a nearby landmark.','ask_prepaid':'Would you like to switch this COD order to prepaid? Reply YES to confirm.','done':'Thank you. Your request has been recorded and the delivery system has been updated.','refuse':'Understood. We will not schedule another attempt. Thank you for letting us know.','abuse':'I’m sorry this has been frustrating. I’ll stop the automated conversation and ask our support team to review it.','stop':'You are opted out of automated delivery messages.','fallback':'I can help reschedule delivery, correct your address, or switch to prepaid. Which would you prefer?'},
'hi':{'open':'नमस्ते {name}! आपके ऑर्डर {awb} की डिलीवरी नहीं हो सकी ({reason})। क्या आप डिलीवरी का नया समय चाहते हैं, पता सुधारना चाहते हैं या प्रीपेड करना चाहते हैं?','ask_slot':'कृपया अगले 3 दिनों में तारीख और स्लॉट बताएं: morning, afternoon या evening।','ask_address':'कृपया पूरा पता, शहर और 6 अंकों का पिनकोड भेजें।','ask_landmark':'कृपया पास का कोई लैंडमार्क बताएं।','ask_prepaid':'क्या आप इस ऑर्डर को प्रीपेड करना चाहते हैं? पुष्टि के लिए YES लिखें।','done':'धन्यवाद। आपका अनुरोध दर्ज कर दिया गया है और डिलीवरी सिस्टम अपडेट कर दिया गया है।','refuse':'समझ गया। हम दोबारा डिलीवरी का प्रयास नहीं करेंगे।','abuse':'माफ़ कीजिए। मैं यह बातचीत रोककर सहायता टीम को भेज रहा हूँ।','stop':'आपको स्वचालित डिलीवरी संदेशों से बाहर कर दिया गया है।','fallback':'मैं डिलीवरी का समय बदलने, पता सुधारने या प्रीपेड करने में मदद कर सकता हूँ।'},
'hinglish':{'open':'Hi {name}! Aapke order {awb} ki delivery nahi ho payi ({reason}). Reschedule, address correct ya prepaid karna chahenge?','ask_slot':'Please next 3 days ki date aur slot bhejein: morning, afternoon ya evening.','ask_address':'Full address, city aur 6-digit pincode share karein.','ask_landmark':'Nearby landmark share karein.','ask_prepaid':'Kya aap COD ko prepaid karna chahenge? Confirm karne ke liye YES likhein.','done':'Thank you! Aapka request record ho gaya hai aur delivery system update kar diya gaya hai.','refuse':'Theek hai. Hum dobara delivery attempt schedule nahi karenge.','abuse':'Sorry for the inconvenience. Main automated chat stop karke support team ko bhej raha hoon.','stop':'Aapko automated delivery messages se opt out kar diya gaya hai.','fallback':'Main reschedule, address correction ya prepaid mein help kar sakta hoon.'},
'ta':{'open':'வணக்கம் {name}! உங்கள் ஆர்டர் {awb} விநியோகம் தோல்வியடைந்தது ({reason}). மீண்டும் விநியோக நேரம் அமைக்கவா, முகவரியைத் திருத்தவா அல்லது முன்பணம் செலுத்தவா?','ask_slot':'அடுத்த 3 நாட்களுக்குள் தேதியையும் நேரத்தையும் தெரிவிக்கவும்: morning, afternoon அல்லது evening.','ask_address':'முழு முகவரி, நகரம் மற்றும் 6 இலக்க அஞ்சல் குறியீட்டை அனுப்பவும்.','ask_landmark':'அருகிலுள்ள அடையாள இடத்தைத் தெரிவிக்கவும்.','ask_prepaid':'இந்த ஆர்டரை முன்பணம் செலுத்தும் முறைக்கு மாற்ற விரும்புகிறீர்களா? YES என பதிலளிக்கவும்.','done':'நன்றி. உங்கள் கோரிக்கை பதிவு செய்யப்பட்டு விநியோக அமைப்பு புதுப்பிக்கப்பட்டது.','refuse':'சரி. மீண்டும் விநியோக முயற்சி செய்யமாட்டோம்.','abuse':'மன்னிக்கவும். இந்த உரையாடலை நிறுத்தி ஆதரவு குழுவிற்கு அனுப்புகிறேன்.','stop':'தானியங்கி விநியோக செய்திகளிலிருந்து விலகியுள்ளீர்கள்.','fallback':'மீண்டும் விநியோகம், முகவரி திருத்தம் அல்லது முன்பணம் செலுத்த உதவ முடியும்.'}}

def detect_language(s):
    if re.search(r'[஀-௿]',s): return 'ta'
    if re.search(r'[ऀ-ॿ]',s): return 'hi'
    if re.search(r'\b(kya|haan|nahi|karna|bhejo|chahiye|mera|aapke)\b',s.lower()): return 'hinglish'
    return 'en'
def mask_pii(s):
    s=re.sub(r'\b[6-9]\d{9}\b','[PHONE]',s)
    s=re.sub(r'\b\d{6}\b','[PINCODE]',s)
    s=re.sub(r'[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}','[EMAIL]',s,flags=re.I)
    return s

def opening(awb, name, reason, lang): return TEXT[lang]['open'].format(name=name or 'customer',awb=awb,reason=reason or 'delivery unsuccessful')

def classify(text):
    t=text.lower().strip()
    if t=='stop' or t.startswith('stop '): return 'optout'
    if any(x in t for x in ['abuse','idiot','stupid','போடா','முட்டாள்','गाली']): return 'abuse'
    if any(x in t for x in ['not ordered','did not order','cancel','refuse','வேண்டாம்','नहीं चाहिए']): return 'refuse'
    if any(x in t for x in ['prepaid','pay online','online payment','yes prepaid']): return 'prepaid'
    if any(x in t for x in ['address','பின்கோடு','pincode','pin code','पता','முகவரி']): return 'address'
    if any(x in t for x in ['morning','afternoon','evening','tomorrow','today','நாளை','காலை','कल','सुबह']): return 'slot'
    if any(x in t for x in ['reschedule','another attempt','deliver','delivery','வரவும்','डिलीवरी']): return 'reschedule'
    return 'unknown'
