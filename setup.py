from setuptools import setup, find_packages

setup(
    name="guardia",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "fastapi",
        "firebase-admin",
        "pytest",
        "httpx",
        "python-multipart",
        "soundfile",
        "numpy",
        "uvicorn",
        "python-jose[cryptography]",
        "pydantic",
        "librosa",
    ],
    extras_require={
        'test': [
            'pytest-asyncio',
            'pytest-cov',
            'pytest-mock',
            'requests',
        ]
    }
)