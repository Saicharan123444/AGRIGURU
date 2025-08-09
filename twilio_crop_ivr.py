# twilio_crop_ivr.py

import os
import requests
from flask import Flask, request
from twilio.twiml.voice_response import VoiceResponse, Gather

app = Flask(__name__)

# --- Configuration ---
WEB_APP_API_URL = "http://127.0.0.1:5000/api/crop-recommendation"
DISEASE_API_URL = "http://127.0.0.1:5000/api/predict-disease"
AGENT_PHONE_NUMBER = "+916304889289"

# --- Language Configuration ---
LANG_CONFIG = {
    '1': { # English
        'code': 'en-IN', 'voice': 'Polly.Aditi',
        'prompts': {
            'menu_crop': "For crop recommendation, press 1.",
            'menu_agent': "To speak with an agent, press 2.",
            'menu_disease': "For crop disease information, press 3.",
            'ask_city': "Please say the name of your city.",
            'ask_crop': "Please say the name of the crop.",
            'connect_agent': "Connecting you to an agent now.",
            'invalid_choice': "Invalid choice. Please call again.",
            'getting_reco': "Getting recommendation for {item}. Please wait.",
            'getting_disease': "Getting disease information for {item}.",
            'no_hear_location': "Sorry, I could not hear your location.",
            'no_hear_crop': "Sorry, I could not hear the crop name.",
            'reco_result': "For {item}, the recommended crop is {result}.",
            'post_action_menu': "To return to the main menu, press 1. To hang up, press 2.",
            'goodbye': "Thank you for calling. Goodbye."
        }
    },
    '2': { # Hindi
        'code': 'hi-IN', 'voice': 'Polly.Aditi',
        'prompts': {
            'menu_crop': "फसल की सिफारिश के लिए 1 दबाएं.",
            'menu_agent': "एजेंट से बात करने के लिए 2 दबाएं.",
            'menu_disease': "फसल रोग की जानकारी के लिए 3 दबाएं.",
            'ask_city': "कृपया अपने शहर का नाम बताएं।",
            'ask_crop': "कृपया फसल का नाम बताएं।",
            'connect_agent': "आपको अब हमारे एजेंट से जोड़ा जा रहा है।",
            'invalid_choice': "अमान्य विकल्प। कृपया दोबारा फोन करें।",
            'getting_reco': "{item} के लिए सिफारिश प्राप्त की जा रही है। कृपया प्रतीक्षा करें।",
            'getting_disease': "{item} के लिए रोग की जानकारी प्राप्त की जा रही है।",
            'no_hear_location': "माफ़ कीजिए, मैं आपका स्थान नहीं सुन सका।",
            'no_hear_crop': "माफ़ कीजिए, मैं फसल का नाम नहीं सुन सका।",
            'reco_result': "{item} के लिए, अनुशंसित फसल है {result}।",
            'post_action_menu': "मुख्य मेनू पर वापस जाने के लिए, 1 दबाएं। कॉल समाप्त करने के लिए, 2 दबाएं।",
            'goodbye': "कॉल करने के लिए धन्यवाद। अलविदा।"
        }
    }
}

# --- Helper Functions ---

def get_recommendation_from_api(location: str) -> str:
    """Sends a request to your web_app.py backend to get a crop recommendation."""
    try:
        payload = {"location": location, "model_type": "basic"}
        response = requests.post(WEB_APP_API_URL, json=payload, timeout=25)
        if response.status_code == 200:
            data = response.json()
            return data['data']['recommended_crop'].capitalize() if data.get('success') else data.get('message', "Could not get a recommendation.")
        return "Sorry, the recommendation service is not responding correctly."
    except Exception as e:
        print(f"ERROR: Could not connect to the web_app.py server: {e}")
        return "Sorry, the recommendation service is currently unavailable."

def get_disease_from_api(crop_name: str) -> str:
    """Calls the web_app.py backend to get a disease prediction."""
    try:
        payload = {"crop_name": crop_name}
        response = requests.post(DISEASE_API_URL, json=payload, timeout=25)
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                prediction_data = data['data']
                if prediction_data['status'] == 'healthy':
                    return "Conditions are favorable for a healthy crop. No major diseases detected."
                else:
                    disease = prediction_data.get('primary_disease', 'a potential disease')
                    risk = prediction_data.get('overall_risk', 'moderate')
                    return f"There is a {risk} risk for {disease}. Please check the app for detailed prevention tips."
            return data.get('message', "Could not get disease information.")
        return "Sorry, the disease prediction service is not responding correctly."
    except Exception as e:
        print(f"ERROR: Could not connect to disease API: {e}")
        return "Sorry, the disease prediction service is currently unavailable."

def add_post_action_menu(response: VoiceResponse, lang: str):
    """Adds a gather for 'return to menu' or 'hangup' options."""
    lang_data = LANG_CONFIG.get(lang, LANG_CONFIG['1'])
    lang_prompts = lang_data['prompts']
    lang_code = lang_data['code']
    voice = lang_data['voice']
    
    gather = Gather(num_digits=1, action=f'/ivr/post-action-handler?lang={lang}', method='POST')
    gather.say(lang_prompts['post_action_menu'], language=lang_code, voice=voice)
    response.append(gather)
    response.redirect(f'/ivr/post-action-menu-redirect?lang={lang}')

@app.route("/ivr/post-action-menu-redirect", methods=['POST'])
def post_action_menu_redirect():
    """Handles the redirect for the post-action menu to replay options."""
    response = VoiceResponse()
    lang = request.args.get('lang', '1')
    add_post_action_menu(response, lang)
    return str(response)

# --- IVR Routes ---

@app.route("/ivr/welcome", methods=['POST'])
def welcome():
    response = VoiceResponse()
    
    response.say("Welcome to the Smart Farming Assistant.", language='en-IN', voice='Polly.Aditi')
    response.say("For English, press 1.", language='en-IN', voice='Polly.Aditi')
    response.pause(length=0.5)
    
    response.say("हिंदी के लिए 2 दबाएं.", language='hi-IN', voice='Polly.Aditi')
    
    gather = Gather(num_digits=1, action='/ivr/menu', method='POST')
    response.append(gather)
    response.redirect('/ivr/welcome')
    return str(response)

@app.route("/ivr/menu", methods=['POST'])
def menu():
    selected_lang = request.values.get('Digits', '1')
    response = VoiceResponse()
    
    lang_data = LANG_CONFIG.get(selected_lang, LANG_CONFIG['1'])
    lang_prompts = lang_data['prompts']
    lang_code = lang_data['code']
    voice = lang_data['voice']
    
    action_url = f'/ivr/action-handler?lang={selected_lang}'

    response.say(lang_prompts['menu_crop'], language=lang_code, voice=voice)
    response.say(lang_prompts['menu_agent'], language=lang_code, voice=voice)
    response.say(lang_prompts['menu_disease'], language=lang_code, voice=voice)

    gather = Gather(num_digits=1, action=action_url, method='POST')
    response.append(gather)
    response.redirect(f'/ivr/menu?Digits={selected_lang}')
    return str(response)

@app.route("/ivr/action-handler", methods=['POST'])
def action_handler():
    choice = request.values.get('Digits')
    lang = request.args.get('lang', '1')
    response = VoiceResponse()

    lang_data = LANG_CONFIG.get(lang, LANG_CONFIG['1'])
    lang_prompts = lang_data['prompts']
    lang_code = lang_data['code']
    voice = lang_data['voice']
    
    if choice == '1': # Crop Recommendation
        action_url = f'/ivr/handle-recommendation?lang={lang}'
        gather = Gather(input='speech', speechTimeout=3, language=lang_code, action=action_url, method='POST')
        gather.say(lang_prompts['ask_city'], language=lang_code, voice=voice)
        response.append(gather)
        response.redirect(f'/ivr/action-handler?lang={lang}&Digits=1')

    elif choice == '2': # Call Agent
        twilio_number = os.environ.get('TWILIO_PHONE_NUMBER')
        response.say(lang_prompts['connect_agent'], language=lang_code, voice=voice)
        if twilio_number:
            response.dial(AGENT_PHONE_NUMBER, caller_id=twilio_number)
        else:
            response.say("Sorry, the agent calling service is not configured.", language='en-IN', voice='Polly.Aditi')
        
    elif choice == '3': # Disease Prediction
        action_url = f'/ivr/handle-disease?lang={lang}'
        gather = Gather(input='speech', speechTimeout=3, language=lang_code, action=action_url, method='POST')
        gather.say(lang_prompts['ask_crop'], language=lang_code, voice=voice)
        response.append(gather)
        response.redirect(f'/ivr/action-handler?lang={lang}&Digits=3')
            
    else:
        response.say(lang_prompts['invalid_choice'], language=lang_code, voice=voice)
        response.hangup()
        
    return str(response)

@app.route("/ivr/handle-recommendation", methods=['POST'])
def handle_recommendation():
    location = request.values.get("SpeechResult", "").strip()
    lang = request.args.get('lang', '1')
    response = VoiceResponse()

    lang_data = LANG_CONFIG.get(lang, LANG_CONFIG['1'])
    lang_prompts = lang_data['prompts']
    lang_code = lang_data['code']
    voice = lang_data['voice']
    
    if not location:
        response.say(lang_prompts['no_hear_location'], language=lang_code, voice=voice)
    else:
        response.say(lang_prompts['getting_reco'].format(item=location), language=lang_code, voice=voice)
        recommended_crop = get_recommendation_from_api(location)
        response.say(lang_prompts['reco_result'].format(item=location, result=recommended_crop), language=lang_code, voice=voice)

    add_post_action_menu(response, lang)
    return str(response)

@app.route("/ivr/handle-disease", methods=['POST'])
def handle_disease():
    crop_name = request.values.get("SpeechResult", "").strip()
    lang = request.args.get('lang', '1')
    response = VoiceResponse()

    lang_data = LANG_CONFIG.get(lang, LANG_CONFIG['1'])
    lang_prompts = lang_data['prompts']
    lang_code = lang_data['code']
    voice = lang_data['voice']

    if not crop_name:
        response.say(lang_prompts['no_hear_crop'], language=lang_code, voice=voice)
    else:
        response.say(lang_prompts['getting_disease'].format(item=crop_name), language=lang_code, voice=voice)
        disease_info = get_disease_from_api(crop_name)
        response.say(disease_info, language=lang_code, voice=voice)
        
    add_post_action_menu(response, lang)
    return str(response)

@app.route("/ivr/post-action-handler", methods=['POST'])
def post_action_handler():
    """Handles choice after an action: 1 for menu, 2 for hangup."""
    choice = request.values.get('Digits')
    lang = request.args.get('lang', '1')
    response = VoiceResponse()

    lang_data = LANG_CONFIG.get(lang, LANG_CONFIG['1'])
    lang_prompts = lang_data['prompts']
    lang_code = lang_data['code']
    voice = lang_data['voice']

    if choice == '1':
        response.redirect(f'/ivr/menu?Digits={lang}')
    elif choice == '2':
        response.say(lang_prompts['goodbye'], language=lang_code, voice=voice)
        response.hangup()
    else:
        add_post_action_menu(response, lang)

    return str(response)

if __name__ == '__main__':
    app.run(port=5003, debug=True, use_reloader=False)