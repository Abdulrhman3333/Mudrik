"""M4 1.3 — shared starter metrics; extend for CV, recommender and system evaluation."""
import numpy as np
from sklearn.metrics import f1_score,mean_absolute_error,confusion_matrix

def macro_f1(y_true,y_pred): return float(f1_score(y_true,y_pred,average='macro',zero_division=0))
def missed_feature_rate(y_true,y_pred):
    truth,pred=np.asarray(y_true),np.asarray(y_pred)
    mask=truth=='feature'
    return float((pred[mask]=='cosmetic').mean()) if mask.any() else None

def mae_vs_median(y_train,y_true,y_pred):
    return {'model':float(mean_absolute_error(y_true,y_pred)), 'median_baseline':float(mean_absolute_error(y_true,np.full(len(y_true),np.median(y_train))))}
# TODO: shared confusion matrix labels, mAP50 adapter, recall, Precision@5, purity, system metrics.
