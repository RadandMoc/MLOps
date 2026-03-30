from sklearn.datasets import load_iris
from sklearn.tree import DecisionTreeClassifier
import joblib


def load_data():
    iris = load_iris()
    return iris.data, iris.target


def train_model(X, y):
    model = DecisionTreeClassifier()
    model.fit(X, y)
    return model


def save_model(model, filename="model.joblib") -> None:
    joblib.dump(model, filename)
