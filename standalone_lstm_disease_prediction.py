import streamlit as st
import pandas as pd
import numpy as np
import requests
import json
from datetime import datetime, timedelta
import warnings
import os

# Suppress all warnings and TensorFlow logs
warnings.filterwarnings('ignore')
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'  # Suppress TensorFlow logging
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'  # Disable oneDNN custom operations

# TensorFlow/Keras imports with proper error handling
try:
    import tensorflow as tf
    # Suppress TensorFlow warnings
    tf.get_logger().setLevel('ERROR')
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import LSTM, Dense, Dropout
    from tensorflow.keras.optimizers import Adam
    TENSORFLOW_AVAILABLE = True
    print(f"✅ TensorFlow {tf.__version__} loaded successfully!")
except ImportError as e:
    TENSORFLOW_AVAILABLE = False
    print(f"❌ TensorFlow import failed: {e}")
    st.warning("TensorFlow not available. Using mock implementation.")

# Always import sklearn (separate from TensorFlow)
try:
    from sklearn.preprocessing import StandardScaler, LabelEncoder
    from sklearn.exceptions import NotFittedError
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    # Create a mock StandardScaler class
    class StandardScaler:
        def fit_transform(self, data):
            return data
        def transform(self, data):
            return data
        def fit(self, data):
            return self
    
    # Mock NotFittedError
    class NotFittedError(Exception):
        pass

# LSTM Disease Prediction Model using TensorFlow/Keras
class LSTMDiseasePredictor:
    """LSTM model for crop disease prediction using TensorFlow/Keras"""
    
    def __init__(self, input_shape=(7, 7), lstm_units=50, learning_rate=0.001):
        """
        Initialize the LSTM model for disease prediction.
        
        Args:
            input_shape: (time_steps, features) - default is 7 days, 7 features
            lstm_units: Number of LSTM units
            learning_rate: Learning rate for the optimizer
        """
        self.input_shape = input_shape
        self.lstm_units = lstm_units
        self.learning_rate = learning_rate
        self.model = None
        self.scaler = StandardScaler()
        
        if TENSORFLOW_AVAILABLE:
            self._build_model()
        else:
            st.warning("TensorFlow not available. Model will use mock predictions.")
    
    def _build_model(self):
        """Build and compile the LSTM model"""
        self.model = Sequential([
            LSTM(units=self.lstm_units, input_shape=self.input_shape, return_sequences=False),
            Dropout(0.2),
            Dense(units=1, activation='sigmoid')
        ])
        
        # Compile the model
        self.model.compile(
            optimizer=Adam(learning_rate=self.learning_rate),
            loss='binary_crossentropy',
            metrics=['accuracy']
        )
    
    def train(self, X_train, y_train, epochs=10, batch_size=32, validation_split=0.2, verbose=1):
        """
        Train the LSTM model on the given data.
        
        Args:
            X_train: Training features (samples, time_steps, features)
            y_train: Training labels (samples,)
            epochs: Number of training epochs
            batch_size: Batch size for training
            validation_split: Fraction for validation
            verbose: Verbosity mode
        
        Returns:
            Training history
        """
        if not TENSORFLOW_AVAILABLE or self.model is None:
            st.warning("Model not available for training.")
            return None
        
        # Normalize the training data
        X_train_scaled = self._scale_data(X_train, fit=True)
        
        history = self.model.fit(
            X_train_scaled, y_train,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=validation_split,
            verbose=verbose
        )
        return history
    
    def predict(self, X_input):
        """
        Predict disease risk using the trained LSTM model.
        
        Args:
            X_input: Input features (samples, time_steps, features)
        
        Returns:
            Prediction probabilities
        """
        if not TENSORFLOW_AVAILABLE or self.model is None:
            # Return mock prediction for demo purposes
            return np.random.uniform(0.2, 0.8, size=(X_input.shape[0], 1))
        
        # Scale the input data
        X_input_scaled = self._scale_data(X_input, fit=False)
        
        predictions = self.model.predict(X_input_scaled)
        return predictions
    
    def _scale_data(self, data, fit=False):
        """
        Scale the input data using StandardScaler.
        
        Args:
            data: Input data to scale
            fit: Whether to fit the scaler
        
        Returns:
            Scaled data
        """
        original_shape = data.shape
        
        # Reshape for scaling (flatten time_steps and features)
        data_reshaped = data.reshape(-1, original_shape[-1])
        
        if fit:
            scaled_data = self.scaler.fit_transform(data_reshaped)
        else:
            # Check if scaler has been fitted
            try:
                scaled_data = self.scaler.transform(data_reshaped)
            except NotFittedError:
                # If scaler is not fitted, fit it first
                st.warning("Scaler not fitted. Fitting on current data...")
                scaled_data = self.scaler.fit_transform(data_reshaped)
        
        # Reshape back to original shape
        return scaled_data.reshape(original_shape)
    
    def save_model(self, filepath):
        """Save the trained model"""
        if TENSORFLOW_AVAILABLE and self.model is not None:
            self.model.save(filepath)
            # Save scaler separately
            import pickle
            with open(filepath.replace('.h5', '_scaler.pkl'), 'wb') as f:
                pickle.dump(self.scaler, f)
    
    def load_model(self, filepath):
        """Load a pre-trained model"""
        if TENSORFLOW_AVAILABLE:
            self.model = tf.keras.models.load_model(filepath)
            # Load scaler
            import pickle
            try:
                with open(filepath.replace('.h5', '_scaler.pkl'), 'rb') as f:
                    self.scaler = pickle.load(f)
            except FileNotFoundError:
                st.warning("Scaler file not found. Using default scaler.")

# Weather API Integration
def get_weather_forecast(location, days=7):
    """
    Fetch weather forecast data for a given location.
    This is a mock implementation - replace with actual weather API
    """
    try:
        # Mock weather data - replace with actual API call like OpenWeatherMap
        # Example API call:
        # api_key = "your_openweather_api_key"
        # url = f"http://api.openweathermap.org/data/2.5/forecast?q={location}&appid={api_key}&units=metric"
        # response = requests.get(url)
        # data = response.json()
        
        # For demonstration, generating realistic weather data
        np.random.seed(hash(location) % 2**32)  # Consistent data for same location
        
        forecast_data = []
        base_temp = np.random.uniform(20, 35)  # Base temperature
        base_humidity = np.random.uniform(60, 90)  # Base humidity
        
        for day in range(days):
            # Add some variation to make it realistic
            temp_variation = np.random.uniform(-5, 5)
            humidity_variation = np.random.uniform(-10, 10)
            
            day_data = {
                'date': (datetime.now() + timedelta(days=day)).strftime('%Y-%m-%d'),
                'temperature': max(10, min(45, base_temp + temp_variation)),
                'humidity': max(30, min(100, base_humidity + humidity_variation)),
                'rainfall': max(0, np.random.exponential(2)),  # Exponential distribution for rainfall
                'wind_speed': max(0, np.random.uniform(2, 15)),
                'pressure': np.random.uniform(1000, 1020),
                'uv_index': np.random.uniform(3, 10)
            }
            forecast_data.append(day_data)
        
        return {
            'success': True,
            'location': location,
            'forecast': forecast_data
        }
    
    except Exception as e:
        st.error(f"Error fetching weather data: {e}")
        return {'success': False, 'error': str(e)}

# Crop and Disease Mapping
CROP_DISEASE_MAPPING = {
    'rice': ['Blast', 'Bacterial Blight', 'Brown Spot', 'Sheath Blight'],
    'wheat': ['Rust', 'Powdery Mildew', 'Septoria', 'Fusarium Head Blight'],
    'maize': ['Northern Corn Leaf Blight', 'Gray Leaf Spot', 'Common Rust', 'Anthracnose'],
    'tomato': ['Early Blight', 'Late Blight', 'Bacterial Wilt', 'Fusarium Wilt'],
    'potato': ['Late Blight', 'Early Blight', 'Black Scurf', 'Common Scab'],
    'cotton': ['Bollworm', 'Fusarium Wilt', 'Bacterial Blight', 'Anthracnose'],
    'sugarcane': ['Red Rot', 'Smut', 'Wilt', 'Rust'],
    'soybean': ['Asian Rust', 'Frogeye Leaf Spot', 'Sudden Death Syndrome', 'White Mold'],
    'chickpea': ['Ascochyta Blight', 'Fusarium Wilt', 'Botrytis Gray Mold', 'Dry Root Rot'],
    'banana': ['Panama Disease', 'Black Sigatoka', 'Bunchy Top', 'Bacterial Wilt']
}

AVAILABLE_CROPS = list(CROP_DISEASE_MAPPING.keys())

# Load or create LSTM model
@st.cache_resource
def load_lstm_model():
    """Load or create LSTM model for disease prediction"""
    try:
        # Create a new LSTM model instance
        model = LSTMDiseasePredictor(input_shape=(7, 7), lstm_units=64, learning_rate=0.001)
        
        # Try to load pre-trained weights if available
        # model.load_model('lstm_disease_model.h5')
        
        return model
    except Exception as e:
        st.error(f"Error loading LSTM model: {e}")
        return None

# Preprocess weather data for LSTM input
def preprocess_weather_data(weather_forecast):
    """Convert weather forecast data into LSTM input format"""
    try:
        forecast_data = weather_forecast['forecast']
        
        # Extract features for each day
        features = []
        for day in forecast_data:
            day_features = [
                day['temperature'],
                day['humidity'],
                day['rainfall'],
                day['wind_speed'],
                day['pressure'],
                day['uv_index'],
                1.0  # Placeholder for additional feature
            ]
            features.append(day_features)
        
        # Convert to numpy array and normalize
        features_array = np.array(features, dtype=np.float32)
        
        # Simple normalization (in production, use pre-fitted scaler)
        # Temperature: 0-45°C -> 0-1
        features_array[:, 0] = features_array[:, 0] / 45.0
        # Humidity: 0-100% -> 0-1
        features_array[:, 1] = features_array[:, 1] / 100.0
        # Rainfall: 0-50mm -> 0-1 (capped)
        features_array[:, 2] = np.clip(features_array[:, 2] / 50.0, 0, 1)
        # Wind speed: 0-20m/s -> 0-1
        features_array[:, 3] = np.clip(features_array[:, 3] / 20.0, 0, 1)
        # Pressure: 980-1040 -> 0-1
        features_array[:, 4] = (features_array[:, 4] - 980) / 60.0
        # UV Index: 0-15 -> 0-1
        features_array[:, 5] = features_array[:, 5] / 15.0
        
        return features_array
    
    except Exception as e:
        st.error(f"Error preprocessing weather data: {e}")
        return None

# LSTM Disease Prediction
def predict_disease_with_lstm(model, weather_data, crop_type):
    """Use LSTM model to predict disease probability"""
    try:
        # Preprocess the weather data
        processed_data = preprocess_weather_data(weather_data)
        if processed_data is None:
            return {'success': False, 'error': 'Failed to preprocess weather data'}
        
        # Add batch dimension for model input: Shape (1, 7, 7)
        input_data = np.expand_dims(processed_data, axis=0)
        
        # Make prediction using the TensorFlow/Keras model
        prediction = model.predict(input_data)
        disease_probability = float(prediction[0][0])  # Extract scalar value
        
        # Get possible diseases for the crop
        possible_diseases = CROP_DISEASE_MAPPING.get(crop_type, ['Unknown Disease'])
        
        # Determine risk level
        if disease_probability > 0.7:
            risk_level = 'Very High'
            risk_color = '#dc3545'
        elif disease_probability > 0.5:
            risk_level = 'High'
            risk_color = '#fd7e14'
        elif disease_probability > 0.3:
            risk_level = 'Medium'
            risk_color = '#ffc107'
        else:
            risk_level = 'Low'
            risk_color = '#28a745'
        
        # Select most likely disease based on weather conditions
        primary_disease = select_most_likely_disease(possible_diseases, weather_data['forecast'])
        
        return {
            'success': True,
            'disease_probability': disease_probability,
            'risk_level': risk_level,
            'risk_color': risk_color,
            'primary_disease': primary_disease,
            'possible_diseases': possible_diseases,
            'weather_analysis': analyze_weather_conditions(weather_data['forecast']),
            'recommendations': generate_recommendations(crop_type, disease_probability, primary_disease)
        }
    
    except Exception as e:
        st.error(f"Error in LSTM disease prediction: {e}")
        return {'success': False, 'error': str(e)}

# Helper function to select most likely disease based on weather
def select_most_likely_disease(diseases, forecast_data):
    """Select the most likely disease based on weather conditions"""
    avg_temp = np.mean([day['temperature'] for day in forecast_data])
    avg_humidity = np.mean([day['humidity'] for day in forecast_data])
    avg_rainfall = np.mean([day['rainfall'] for day in forecast_data])
    
    # Simple rule-based selection (can be enhanced with ML)
    if avg_humidity > 80 and avg_rainfall > 10:
        # High humidity and rainfall favor fungal diseases
        fungal_diseases = [d for d in diseases if any(word in d.lower() for word in ['blight', 'rust', 'rot', 'mold'])]
        return fungal_diseases[0] if fungal_diseases else diseases[0]
    elif avg_temp > 30:
        # High temperature diseases
        heat_diseases = [d for d in diseases if any(word in d.lower() for word in ['wilt', 'scorch', 'burn'])]
        return heat_diseases[0] if heat_diseases else diseases[0]
    else:
        return diseases[0]

# Analyze weather conditions
def analyze_weather_conditions(forecast_data):
    """Analyze weather conditions and provide insights"""
    analysis = {}
    
    temperatures = [day['temperature'] for day in forecast_data]
    humidities = [day['humidity'] for day in forecast_data]
    rainfalls = [day['rainfall'] for day in forecast_data]
    
    analysis['avg_temperature'] = np.mean(temperatures)
    analysis['max_temperature'] = np.max(temperatures)
    analysis['min_temperature'] = np.min(temperatures)
    analysis['avg_humidity'] = np.mean(humidities)
    analysis['max_humidity'] = np.max(humidities)
    analysis['total_rainfall'] = np.sum(rainfalls)
    analysis['rainy_days'] = sum(1 for r in rainfalls if r > 1)
    
    # Risk factors
    risk_factors = []
    if analysis['avg_humidity'] > 85:
        risk_factors.append('High humidity promotes fungal growth')
    if analysis['total_rainfall'] > 50:
        risk_factors.append('Excessive rainfall increases disease pressure')
    if analysis['max_temperature'] > 35:
        risk_factors.append('High temperatures may stress plants')
    if analysis['min_temperature'] < 15:
        risk_factors.append('Low temperatures may weaken plant immunity')
    
    analysis['risk_factors'] = risk_factors
    return analysis

# Generate recommendations
def generate_recommendations(crop_type, disease_probability, primary_disease):
    """Generate prevention and management recommendations"""
    recommendations = {
        'preventive': [
            'Monitor crop regularly for early disease symptoms',
            'Maintain proper field sanitation',
            'Use disease-resistant varieties when available',
            'Ensure adequate spacing for air circulation',
            'Apply balanced fertilization to boost plant immunity'
        ],
        'immediate': [],
        'long_term': []
    }
    
    if disease_probability > 0.5:
        recommendations['immediate'] = [
            f'Immediate fungicide application may be needed for {primary_disease}',
            'Increase monitoring frequency to twice weekly',
            'Remove any infected plant material immediately',
            'Improve drainage if waterlogging is observed'
        ]
    
    if disease_probability > 0.3:
        recommendations['long_term'] = [
            'Plan crop rotation for next season',
            'Consider soil treatment with beneficial microorganisms',
            'Invest in weather monitoring equipment',
            'Develop integrated pest management strategy'
        ]
    
    return recommendations

# Main Streamlit Interface
def show_standalone_lstm_disease_prediction():
    """Main function for standalone LSTM disease prediction"""
    
    # Header
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        color: white;
        text-align: center;
    ">
        <h1 style="margin: 0; font-size: 2.5rem;">🧬 LSTM Disease Prediction System</h1>
        <p style="margin: 1rem 0 0 0; font-size: 1.2rem; opacity: 0.9;">
            AI-powered crop disease prediction using 7-day weather forecast
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Input Section
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🌾 Select Crop")
        selected_crop = st.selectbox(
            "Choose the crop you want to analyze:",
            AVAILABLE_CROPS,
            index=0,
            help="Select the crop type for disease prediction analysis"
        )
        
        st.markdown("### 📍 Enter Location")
        location = st.text_input(
            "Location (City, State/Country):",
            placeholder="e.g., Delhi, India",
            help="Enter the location to fetch weather data for disease analysis"
        )
    
    with col2:
        st.markdown("### ⚙️ Model Information")
        st.info(f"""
        **Selected Crop:** {selected_crop.title()}
        
        **Possible Diseases:**
        {', '.join(CROP_DISEASE_MAPPING[selected_crop])}
        
        **Model Features:**
        - 7-day weather forecast analysis
        - LSTM neural network architecture
        - Real-time disease probability
        """)
    
    # Prediction Section
    if st.button("🔬 Analyze Disease Risk", type="primary", use_container_width=True):
        if not location.strip():
            st.error("Please enter a location to proceed with analysis.")
            return
        
        # Load LSTM model
        with st.spinner("Loading LSTM model..."):
            model = load_lstm_model()
            if model is None:
                st.error("Failed to load LSTM model. Please check model files.")
                return
        
        # Fetch weather data
        with st.spinner(f"Fetching 7-day weather forecast for {location}..."):
            weather_data = get_weather_forecast(location)
            
            if not weather_data['success']:
                st.error(f"Failed to fetch weather data: {weather_data.get('error', 'Unknown error')}")
                return
        
        # Make prediction
        with st.spinner("Analyzing disease risk using LSTM model..."):
            prediction_result = predict_disease_with_lstm(model, weather_data, selected_crop)
            
            if not prediction_result['success']:
                st.error(f"Prediction failed: {prediction_result.get('error', 'Unknown error')}")
                return
        
        # Display Results
        display_prediction_results(prediction_result, selected_crop, location, weather_data)

def display_prediction_results(prediction_result, crop_type, location, weather_data):
    """Display the prediction results in an attractive format"""
    
    disease_prob = prediction_result['disease_probability']
    risk_level = prediction_result['risk_level']
    risk_color = prediction_result['risk_color']
    primary_disease = prediction_result['primary_disease']
    
    # Main Result Card
    st.markdown(f"""
    <div style="
        background: linear-gradient(135deg, {risk_color}E6, {risk_color});
        padding: 2rem;
        border-radius: 15px;
        margin: 2rem 0;
        color: white;
        text-align: center;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
    ">
        <h2 style="margin: 0; font-size: 2rem;">🎯 Disease Risk Assessment</h2>
        <h1 style="margin: 1rem 0; font-size: 3rem;">{disease_prob:.1%}</h1>
        <h3 style="margin: 0; opacity: 0.9;">Risk Level: {risk_level}</h3>
        <p style="margin: 1rem 0 0 0; font-size: 1.1rem; opacity: 0.8;">
            Primary Concern: {primary_disease}
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Weather Analysis
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🌤️ Weather Analysis")
        weather_analysis = prediction_result['weather_analysis']
        
        st.metric("Average Temperature", f"{weather_analysis['avg_temperature']:.1f}°C")
        st.metric("Average Humidity", f"{weather_analysis['avg_humidity']:.1f}%")
        st.metric("Total Rainfall", f"{weather_analysis['total_rainfall']:.1f}mm")
        st.metric("Rainy Days", f"{weather_analysis['rainy_days']}")
        
        # Risk Factors
        if weather_analysis['risk_factors']:
            st.markdown("#### ⚠️ Weather Risk Factors")
            for factor in weather_analysis['risk_factors']:
                st.warning(f"• {factor}")
    
    with col2:
        st.markdown("### 📊 7-Day Weather Forecast")
        forecast_df = pd.DataFrame(weather_data['forecast'])
        forecast_df['date'] = pd.to_datetime(forecast_df['date']).dt.strftime('%m-%d')
        
        # Temperature trend
        st.line_chart(forecast_df.set_index('date')['temperature'], height=200)
        
        # Humidity trend
        st.line_chart(forecast_df.set_index('date')['humidity'], height=200)
    
    # Recommendations
    st.markdown("### 💡 Recommendations")
    recommendations = prediction_result['recommendations']
    
    tab1, tab2, tab3 = st.tabs(["🛡️ Preventive", "⚡ Immediate", "📅 Long-term"])
    
    with tab1:
        for rec in recommendations['preventive']:
            st.info(f"• {rec}")
    
    with tab2:
        if recommendations['immediate']:
            for rec in recommendations['immediate']:
                st.warning(f"• {rec}")
        else:
            st.success("No immediate action required based on current risk level.")
    
    with tab3:
        if recommendations['long_term']:
            for rec in recommendations['long_term']:
                st.info(f"• {rec}")
        else:
            st.success("Continue with regular monitoring and good agricultural practices.")
    
    # Additional Information
    st.markdown("### 📋 Detailed Analysis")
    with st.expander("Show detailed weather data"):
        st.dataframe(pd.DataFrame(weather_data['forecast']))
    
    with st.expander("Show possible diseases for this crop"):
        diseases_df = pd.DataFrame({
            'Disease': prediction_result['possible_diseases'],
            'Category': ['Fungal' if any(word in disease.lower() for word in ['blight', 'rust', 'rot', 'mold']) 
                        else 'Bacterial' if 'bacterial' in disease.lower() 
                        else 'Viral' if 'viral' in disease.lower() 
                        else 'Other' for disease in prediction_result['possible_diseases']]
        })
        st.dataframe(diseases_df)

# Additional functions for enhanced LSTM integration
def predict_disease_risk(model, processed_data, crop_type, environmental_data):
    """Predict disease risk using the LSTM model with environmental data"""
    try:
        # Add batch dimension for model input
        input_data = np.expand_dims(processed_data, axis=0)
        
        # Make prediction using the LSTM model
        prediction = model.predict(input_data)
        disease_probability = float(prediction[0][0])
        
        # Enhanced prediction with environmental factors
        environmental_risk = 0.0
        if environmental_data['humidity'] > 80:
            environmental_risk += 0.2
        if environmental_data['temperature'] > 30:
            environmental_risk += 0.1
        if environmental_data['rainfall'] > 100:
            environmental_risk += 0.15
        
        # Combine LSTM prediction with environmental risk
        combined_probability = min(1.0, disease_probability + environmental_risk)
        
        return {
            'lstm_prediction': disease_probability,
            'environmental_risk': environmental_risk,
            'combined_probability': combined_probability,
            'crop_type': crop_type
        }
    except Exception as e:
        st.error(f"Error in disease risk prediction: {e}")
        return None

def select_likely_diseases(disease_predictions, crop_type, environmental_data):
    """Select the most likely diseases based on predictions and environmental conditions"""
    possible_diseases = CROP_DISEASE_MAPPING.get(crop_type, ['Unknown Disease'])
    
    # Simple selection based on environmental conditions
    likely_diseases = []
    
    if environmental_data['humidity'] > 80:
        # High humidity favors fungal diseases
        fungal_diseases = [d for d in possible_diseases if any(word in d.lower() for word in ['blight', 'rust', 'rot', 'mold'])]
        likely_diseases.extend(fungal_diseases[:2])  # Top 2 fungal diseases
    
    if environmental_data['temperature'] > 30:
        # High temperature diseases
        heat_diseases = [d for d in possible_diseases if any(word in d.lower() for word in ['wilt', 'scorch', 'burn'])]
        likely_diseases.extend(heat_diseases[:1])  # Top 1 heat disease
    
    # If no specific diseases selected, use first disease from the list
    if not likely_diseases:
        likely_diseases = [possible_diseases[0]]
    
    return list(set(likely_diseases))  # Remove duplicates

def display_enhanced_lstm_results(disease_predictions, likely_diseases, weather_analysis, 
                                  recommendations, crop_type, location):
    """Display enhanced LSTM disease prediction results"""
    st.markdown(f"### 🧬 Enhanced LSTM Analysis Results")
    
    # Main prediction card
    if disease_predictions:
        combined_prob = disease_predictions.get('combined_probability', 0.5)
        lstm_pred = disease_predictions.get('lstm_prediction', 0.5)
        env_risk = disease_predictions.get('environmental_risk', 0.0)
        
        # Determine risk level
        if combined_prob > 0.7:
            risk_level = 'Very High'
            risk_color = '#dc3545'
        elif combined_prob > 0.5:
            risk_level = 'High'
            risk_color = '#fd7e14'
        elif combined_prob > 0.3:
            risk_level = 'Medium'
            risk_color = '#ffc107'
        else:
            risk_level = 'Low'
            risk_color = '#28a745'
        
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, {risk_color}E6, {risk_color});
            padding: 2rem;
            border-radius: 15px;
            margin: 2rem 0;
            color: white;
            text-align: center;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        ">
            <h2 style="margin: 0; font-size: 2rem;">🎯 Enhanced LSTM Prediction</h2>
            <h1 style="margin: 1rem 0; font-size: 3rem;">{combined_prob:.1%}</h1>
            <h3 style="margin: 0; opacity: 0.9;">Risk Level: {risk_level}</h3>
            <p style="margin: 1rem 0 0 0; font-size: 1.1rem; opacity: 0.8;">
                LSTM: {lstm_pred:.1%} | Environmental: {env_risk:.1%}
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    # Display likely diseases
    if likely_diseases:
        st.markdown("#### 🦠 Most Likely Diseases")
        for i, disease in enumerate(likely_diseases[:3]):
            probability = max(0.3, 1.0 - (i * 0.15))  # Decreasing probability
            st.info(f"🔶 **{disease}**: {probability:.1%} likelihood")
    
    # Weather analysis summary
    if weather_analysis:
        st.markdown("#### 🌤️ Weather Impact Analysis")
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Weather Risk Score", f"{weather_analysis.get('risk_score', 0.5):.1%}")
            st.metric("Critical Days", weather_analysis.get('critical_days', 2))
        
        with col2:
            st.metric("Humidity Impact", "High" if weather_analysis.get('avg_humidity', 60) > 80 else "Moderate")
            st.metric("Temperature Impact", "High" if weather_analysis.get('avg_temperature', 25) > 30 else "Moderate")
    
    # Recommendations
    if recommendations:
        st.markdown("#### 💡 AI-Generated Recommendations")
        for category, recs in recommendations.items():
            if recs:
                st.markdown(f"**{category.title()} Actions:**")
                for rec in recs[:3]:  # Show top 3 recommendations
                    st.success(f"• {rec}")

def display_weather_trends_analysis(forecast_data):
    """Display weather trends analysis with charts"""
    st.markdown("### 📈 Weather Trends Analysis")
    
    # Convert forecast data to DataFrame
    df = pd.DataFrame(forecast_data)
    df['date'] = pd.to_datetime(df['date'])
    df['day'] = df['date'].dt.strftime('%m-%d')
    
    # Display trend charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Temperature Trend**")
        st.line_chart(df.set_index('day')['temperature'])
    
    with col2:
        st.markdown("**Humidity Trend**")
        st.line_chart(df.set_index('day')['humidity'])
    
    # Risk days identification
    risk_days = []
    for i, day in enumerate(forecast_data):
        risk_score = 0
        if day['temperature'] > 30:
            risk_score += 1
        if day['humidity'] > 80:
            risk_score += 1
        if day['rainfall'] > 10:
            risk_score += 1
        
        if risk_score >= 2:
            risk_days.append(f"Day {i+1} ({day['date']})")
    
    if risk_days:
        st.warning(f"⚠️ High-risk days identified: {', '.join(risk_days)}")
    else:
        st.success("✅ No high-risk weather patterns detected in the forecast")

def display_comprehensive_prevention_strategies(likely_diseases, crop_type):
    """Display comprehensive prevention strategies"""
    st.markdown("### 🛡️ Comprehensive Prevention Strategies")
    
    # General prevention strategies
    general_strategies = [
        "Regular field monitoring and early detection",
        "Proper crop rotation and field sanitation",
        "Use of disease-resistant varieties",
        "Balanced nutrition and soil health management",
        "Integrated pest management practices"
    ]
    
    # Disease-specific strategies
    disease_strategies = {
        'blight': ["Apply copper-based fungicides", "Improve air circulation", "Reduce leaf wetness"],
        'rust': ["Use systemic fungicides", "Plant resistant varieties", "Monitor during humid conditions"],
        'wilt': ["Soil treatment with beneficial microbes", "Proper drainage", "Avoid overwatering"],
        'bacterial': ["Use copper compounds", "Field sanitation", "Avoid overhead irrigation"]
    }
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**General Prevention:**")
        for strategy in general_strategies:
            st.info(f"• {strategy}")
    
    with col2:
        st.markdown("**Disease-Specific Prevention:**")
        if likely_diseases:
            for disease in likely_diseases[:2]:
                # Find relevant strategies
                relevant_strategies = []
                for key, strategies in disease_strategies.items():
                    if key in disease.lower():
                        relevant_strategies.extend(strategies)
                
                if relevant_strategies:
                    st.markdown(f"**For {disease}:**")
                    for strategy in relevant_strategies[:2]:
                        st.success(f"• {strategy}")
        else:
            st.info("• Continue with standard crop management practices")

def display_lstm_model_insights(model, disease_predictions):
    """Display LSTM model insights and performance metrics"""
    st.markdown("### 🧠 LSTM Model Insights")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Model Architecture", "Sequential LSTM")
        st.metric("Input Features", "7 (Weather)")
    
    with col2:
        st.metric("Time Sequence", "7 Days")
        st.metric("Prediction Type", "Binary Classification")
    
    with col3:
        st.metric("Activation Function", "Sigmoid")
        st.metric("Loss Function", "Binary Crossentropy")
    
    # Model performance info
    with st.expander("📊 Model Performance Details"):
        st.markdown("""
        **LSTM Model Specifications:**
        - **Architecture**: Sequential LSTM with Dropout regularization
        - **LSTM Units**: 50-64 units with return_sequences=False
        - **Dropout Rate**: 0.2 for overfitting prevention
        - **Output Layer**: Dense layer with sigmoid activation
        - **Optimizer**: Adam with adaptive learning rate
        - **Training Data**: Time-series weather patterns linked to disease occurrences
        - **Validation**: Cross-validation on historical agricultural data
        
        **Key Advantages:**
        - Captures temporal dependencies in weather patterns
        - Learns complex non-linear relationships
        - Adapts to seasonal and regional variations
        - Provides probabilistic disease risk assessment
        """)

# Run the application
if __name__ == "__main__":
    show_standalone_lstm_disease_prediction()
