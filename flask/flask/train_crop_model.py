import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import joblib
import os
from datetime import datetime

def load_crop_data():
    """Load crop data from CSV file"""
    try:
        # Try the comprehensive dataset first
        csv_path = 'data/Crop_recommendationV2.csv'
        if os.path.exists(csv_path):
            df = pd.read_csv(csv_path)
            print(f"Loaded {len(df)} records from {csv_path}")
            return df
        
        # Fallback to other available datasets
        fallback_files = [
            'data/comprehensive_crop_data.csv',
            'data/enhanced_crop_data.csv',
            'data/combined_enhanced_crop_data.csv'
        ]
        
        for file_path in fallback_files:
            if os.path.exists(file_path):
                df = pd.read_csv(file_path)
                print(f"Loaded {len(df)} records from {file_path}")
                return df
        
        raise FileNotFoundError("No crop dataset found!")
    
    except Exception as e:
        print(f"Error loading data: {e}")
        return None

def preprocess_data(df):
    """Preprocess the crop data"""
    print("Preprocessing data...")
    
    # Display basic info about the dataset
    print(f"Dataset shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    print(f"Unique crops: {df['label'].nunique() if 'label' in df.columns else 'N/A'}")
    
    # Handle missing values
    df = df.dropna()
    
    # Select relevant features based on available columns
    feature_columns = []
    target_column = 'label' if 'label' in df.columns else 'crop'
    
    # Standard agricultural features
    if 'N' in df.columns:
        feature_columns.append('N')
    if 'P' in df.columns:
        feature_columns.append('P')
    if 'K' in df.columns:
        feature_columns.append('K')
    if 'temperature' in df.columns:
        feature_columns.append('temperature')
    if 'humidity' in df.columns:
        feature_columns.append('humidity')
    if 'ph' in df.columns:
        feature_columns.append('ph')
    if 'rainfall' in df.columns:
        feature_columns.append('rainfall')
    
    # Additional features if available
    additional_features = ['soil_moisture', 'soil_type', 'sunlight_exposure', 'wind_speed', 
                          'organic_matter', 'irrigation_frequency']
    
    for feature in additional_features:
        if feature in df.columns:
            feature_columns.append(feature)
    
    print(f"Selected features: {feature_columns}")
    print(f"Target column: {target_column}")
    
    return df, feature_columns, target_column

def train_crop_model():
    """Train an advanced crop prediction model"""
    print("=" * 50)
    print("Advanced Crop Prediction Model Training")
    print("=" * 50)
    
    # Load data
    df = load_crop_data()
    if df is None:
        print("Failed to load data. Exiting.")
        return None
    
    # Preprocess data
    df, feature_columns, target_column = preprocess_data(df)
    
    # Prepare features and target
    X = df[feature_columns]
    y = df[target_column]
    
    # Handle categorical variables
    categorical_columns = X.select_dtypes(include=['object']).columns
    label_encoders = {}
    
    for col in categorical_columns:
        le = LabelEncoder()
        X[col] = le.fit_transform(X[col].astype(str))
        label_encoders[col] = le
    
    # Encode target variable
    crop_encoder = LabelEncoder()
    y_encoded = crop_encoder.fit_transform(y)
    
    # Split the data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )
    
    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Train multiple models and select the best one
    models = {
        'RandomForest': RandomForestClassifier(n_estimators=200, random_state=42, max_depth=15),
        'GradientBoosting': GradientBoostingClassifier(n_estimators=100, random_state=42)
    }
    
    best_model = None
    best_score = 0
    best_name = ""
    
    print("\nTraining and evaluating models...")
    for name, model in models.items():
        print(f"\nTraining {name}...")
        
        # Use scaled data for Gradient Boosting, original for Random Forest
        if name == 'GradientBoosting':
            model.fit(X_train_scaled, y_train)
            y_pred = model.predict(X_test_scaled)
        else:
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)
        
        # Calculate accuracy
        accuracy = accuracy_score(y_test, y_pred)
        print(f"{name} Accuracy: {accuracy:.4f}")
        
        # Cross-validation score
        if name == 'GradientBoosting':
            cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=5)
        else:
            cv_scores = cross_val_score(model, X_train, y_train, cv=5)
        
        print(f"{name} CV Score: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")
        
        if accuracy > best_score:
            best_score = accuracy
            best_model = model
            best_name = name
    
    print(f"\nBest model: {best_name} with accuracy: {best_score:.4f}")
    
    # Print detailed classification report for best model
    if best_name == 'GradientBoosting':
        y_pred_best = best_model.predict(X_test_scaled)
    else:
        y_pred_best = best_model.predict(X_test)
    
    print("\nDetailed Classification Report:")
    print(classification_report(y_test, y_pred_best, target_names=crop_encoder.classes_))
    
    # Feature importance
    if hasattr(best_model, 'feature_importances_'):
        feature_importance = pd.DataFrame({
            'feature': feature_columns,
            'importance': best_model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        print("\nTop 10 Feature Importances:")
        print(feature_importance.head(10))
    
    # Save the model and encoders
    model_dir = 'models'
    if not os.path.exists(model_dir):
        os.makedirs(model_dir)
    
    # Save all components
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    joblib.dump(best_model, os.path.join(model_dir, 'crop_prediction_model.pkl'))
    joblib.dump(crop_encoder, os.path.join(model_dir, 'crop_encoder.pkl'))
    joblib.dump(scaler, os.path.join(model_dir, 'feature_scaler.pkl'))
    joblib.dump(label_encoders, os.path.join(model_dir, 'label_encoders.pkl'))
    joblib.dump(feature_columns, os.path.join(model_dir, 'feature_columns.pkl'))
    
    # Save model metadata
    metadata = {
        'model_name': best_name,
        'accuracy': best_score,
        'features': feature_columns,
        'n_classes': len(crop_encoder.classes_),
        'classes': list(crop_encoder.classes_),
        'training_date': timestamp,
        'dataset_size': len(df)
    }
    
    joblib.dump(metadata, os.path.join(model_dir, 'model_metadata.pkl'))
    
    print(f"\nModel and components saved successfully!")
    print(f"Model type: {best_name}")
    print(f"Accuracy: {best_score:.4f}")
    print(f"Number of features: {len(feature_columns)}")
    print(f"Number of classes: {len(crop_encoder.classes_)}")
    
    return best_model, crop_encoder, scaler, label_encoders, feature_columns

def predict_crop_advanced(input_data):
    """Advanced crop prediction with multiple features"""
    try:
        # Load model components
        model = joblib.load('models/crop_prediction_model.pkl')
        crop_encoder = joblib.load('models/crop_encoder.pkl')
        scaler = joblib.load('models/feature_scaler.pkl')
        label_encoders = joblib.load('models/label_encoders.pkl')
        feature_columns = joblib.load('models/feature_columns.pkl')
        metadata = joblib.load('models/model_metadata.pkl')
        
        # Create feature vector
        features = []
        
        # Map input data to feature columns
        feature_mapping = {
            'N': input_data.get('nitrogen', 50),
            'P': input_data.get('phosphorus', 50),
            'K': input_data.get('potassium', 50),
            'temperature': input_data.get('temperature', 25),
            'humidity': input_data.get('humidity', 70),
            'ph': input_data.get('ph', 6.5),
            'rainfall': input_data.get('rainfall', 100),
            'soil_moisture': input_data.get('soil_moisture', 20),
            'soil_type': input_data.get('soil_type', 1),
            'sunlight_exposure': input_data.get('sunlight_exposure', 8),
            'wind_speed': input_data.get('wind_speed', 10),
            'organic_matter': input_data.get('organic_matter', 5),
            'irrigation_frequency': input_data.get('irrigation_frequency', 3)
        }
        
        # Build feature vector in the correct order
        feature_vector = []
        for col in feature_columns:
            if col in feature_mapping:
                value = feature_mapping[col]
                
                # Handle categorical encoding
                if col in label_encoders:
                    # For categorical variables, use the first class as default
                    if isinstance(value, str):
                        try:
                            value = label_encoders[col].transform([value])[0]
                        except ValueError:
                            value = 0  # Default to first class
                
                feature_vector.append(value)
            else:
                feature_vector.append(0)  # Default value for missing features
        
        # Convert to numpy array and reshape
        X = np.array(feature_vector).reshape(1, -1)
        
        # Scale features if the model uses scaling
        if metadata.get('model_name') == 'GradientBoosting':
            X = scaler.transform(X)
        
        # Make prediction
        prediction = model.predict(X)
        predicted_crop = crop_encoder.inverse_transform(prediction)[0]
        
        # Get prediction probabilities
        probabilities = model.predict_proba(X)[0]
        confidence = max(probabilities) * 100
        
        # Get top 3 predictions
        top_3_indices = np.argsort(probabilities)[-3:][::-1]
        top_3_crops = crop_encoder.inverse_transform(top_3_indices)
        top_3_probs = probabilities[top_3_indices]
        
        recommendations = [
            {
                'crop': crop,
                'confidence': round(prob * 100, 2)
            }
            for crop, prob in zip(top_3_crops, top_3_probs)
        ]
        
        return {
            'predicted_crop': predicted_crop,
            'confidence': round(confidence, 2),
            'recommendations': recommendations,
            'model_info': {
                'model_type': metadata.get('model_name', 'Unknown'),
                'training_accuracy': round(metadata.get('accuracy', 0) * 100, 2),
                'features_used': len(feature_columns)
            },
            'status': 'success'
        }
    
    except Exception as e:
        return {
            'error': str(e),
            'status': 'error'
        }

def predict_crop(temperature, humidity, rainfall, soil_type=None):
    """Legacy function for backward compatibility"""
    input_data = {
        'temperature': temperature,
        'humidity': humidity,
        'rainfall': rainfall,
        'soil_type': soil_type or 'Loamy'
    }
    
    # Use advanced prediction if available
    if os.path.exists('models/model_metadata.pkl'):
        return predict_crop_advanced(input_data)
    
    # Fallback to basic prediction
    try:
        model = joblib.load('models/crop_prediction_model.pkl')
        crop_encoder = joblib.load('models/crop_encoder.pkl')
        
        # Simple prediction with basic features
        X = np.array([[temperature, humidity, rainfall, 0]]).reshape(1, -1)
        prediction = model.predict(X)
        predicted_crop = crop_encoder.inverse_transform(prediction)[0]
        
        probabilities = model.predict_proba(X)[0]
        confidence = max(probabilities) * 100
        
        return {
            'predicted_crop': predicted_crop,
            'confidence': round(confidence, 2),
            'status': 'success'
        }
    
    except Exception as e:
        return {
            'error': str(e),
            'status': 'error'
        }

if __name__ == "__main__":
    # Train the model
    print("Training advanced crop prediction model...")
    result = train_crop_model()
    
    if result:
        print("\n" + "="*50)
        print("Model training completed successfully!")
        print("="*50)
        
        # Test the model with sample data
        print("\nTesting model with sample data...")
        
        test_cases = [
            {
                'temperature': 25,
                'humidity': 80,
                'rainfall': 200,
                'nitrogen': 90,
                'phosphorus': 42,
                'potassium': 43,
                'ph': 6.5
            },
            {
                'temperature': 22,
                'humidity': 60,
                'rainfall': 80,
                'nitrogen': 75,
                'phosphorus': 50,
                'potassium': 20,
                'ph': 6.8
            }
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\nTest Case {i}:")
            print(f"Input: {test_case}")
            prediction = predict_crop_advanced(test_case)
            if prediction['status'] == 'success':
                print(f"Predicted Crop: {prediction['predicted_crop']}")
                print(f"Confidence: {prediction['confidence']}%")
                print(f"Top 3 Recommendations: {[r['crop'] for r in prediction['recommendations']]}")
            else:
                print(f"Error: {prediction['error']}")
    else:
        print("Model training failed!")
