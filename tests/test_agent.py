from app.agent import detect_language, classify, mask_pii

def test_language():
    assert detect_language('வணக்கம்')=='ta'
    assert detect_language('नमस्ते')=='hi'
    assert detect_language('kal delivery bhejo')=='hinglish'

def test_intents():
    assert classify('STOP')=='optout'
    assert classify('I did not order this')=='refuse'
    assert classify('please deliver tomorrow morning')=='slot'

def test_masking():
    assert '9876543210' not in mask_pii('Call 9876543210')
