from setuptools import setup, find_packages

setup(
    name="vnc-perplexity-api-server",
    version="1.0.0",
    description="OpenAI/Anthropic compatible API server using VNC + Perplexity automation",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="AutoEmail Team",
    python_requires=">=3.9",
    packages=find_packages(),
    install_requires=[
        "fastapi>=0.104.1",
        "uvicorn[standard]>=0.24.0",
        "pydantic>=2.5.0",
        "pyperclip>=1.8.2",
        "requests>=2.31.0",
        "python-multipart>=0.0.6",
        "httpx>=0.25.2",
        "aiofiles>=23.2.0",
        "python-json-logger>=2.0.7",
    ],
    extras_require={
        "test": [
            "pytest>=7.4.3",
            "pytest-asyncio>=0.21.1",
            "pytest-cov>=4.1.0",
        ],
        "dev": [
            "black>=23.0.0",
            "isort>=5.12.0",
            "flake8>=6.0.0",
            "mypy>=1.5.0",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: POSIX :: Linux",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Internet :: WWW/HTTP :: HTTP Servers",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    entry_points={
        "console_scripts": [
            "perplexity-server=main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["scripts/*.sh", "*.md", "*.txt"],
    },
)