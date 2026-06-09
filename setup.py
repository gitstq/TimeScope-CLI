from setuptools import setup, find_packages

setup(
    name="timescope-cli",
    version="1.0.0",
    description="轻量级终端 AI 时效性多源研究引擎",
    author="TimeScope Team",
    license="MIT",
    python_requires=">=3.9",
    py_modules=["timescope"],
    entry_points={
        "console_scripts": [
            "timescope=timescope:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Internet :: WWW/HTTP",
        "Topic :: Scientific/Engineering :: Information Analysis",
        "Environment :: Console",
    ],
)
