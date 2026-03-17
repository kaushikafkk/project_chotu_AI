from setuptools import setup, find_packages

setup(
    name="chotu",
    version="0.1.0",
    description="CHOTU — Local Autonomous AI Software Engineer",
    author="Kaushik",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "requests>=2.31.0",
        "pyyaml>=6.0",
        "fastapi>=0.110.0",
        "uvicorn[standard]>=0.27.0",
        "websockets>=12.0",
        "click>=8.1.0",
        "chromadb>=0.4.22",
        "pydantic>=2.0.0",
        "gitpython>=3.1.40",
        "networkx>=3.2",
    ],
    entry_points={
        "console_scripts": [
            "chotu=chotu.cli:main",
        ],
    },
)
