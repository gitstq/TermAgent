"""
TermAgent - 轻量级终端AI编码代理CLI工具
"""

from setuptools import setup, find_packages

setup(
    name="termagent",
    version="0.1.0",
    description="轻量级终端AI编码代理CLI工具",
    long_description=open("README.md", encoding="utf-8").read() if __import__("os").path.exists("README.md") else "",
    long_description_content_type="text/markdown",
    author="TermAgent",
    license="MIT",
    python_requires=">=3.9",
    packages=find_packages(),
    install_requires=[],
    extras_require={
        "httpx": ["httpx>=0.24.0"],
        "dev": [
            "pytest>=7.0",
            "pytest-cov>=4.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "termagent=termagent.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Environment :: Console",
    ],
)
