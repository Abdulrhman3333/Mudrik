"""Map the trained classifier's decision to a workflow without changing the spec."""
import math


def route_change(prediction: dict, confidence_threshold: float = 0.6) -> str:
    routes = {'cosmetic': 'patch', 'content': 'patch', 'feature': 'impact',
              'structural': 'impact', 'vague': 'diagnosis', 'question': 'answer'}
    confidence = prediction['confidence']
    if not math.isfinite(confidence) or not 0 <= confidence <= 1 or prediction['label'] not in routes:
        raise ValueError('Invalid classifier prediction')
    # The adapter already applied its calibrated manifest threshold (currently 0.4).
    if prediction.get('ask_question', confidence < confidence_threshold):
        return 'clarify'
    return routes[prediction['label']]
