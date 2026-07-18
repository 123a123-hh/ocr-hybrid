from setuptools import setup, find_packages

setup(
    name="ocr-cli",
    version="1.0.0",
    description="PP-OCRv6 + RapidDoc 双引擎 OCR 命令行工具",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    package_dir={"": "src"},
    packages=find_packages(where="src", include=["ocr_cli", "ocr_cli.*"]),
    entry_points={"console_scripts": ["ocr=ocr_cli.cli:main"]},
    python_requires=">=3.10",
    install_requires=[
        "Pillow>=10.0",
        "PyMuPDF>=1.23",
    ],
    extras_require={
        "paddle": ["paddlepaddle==3.2.2", "paddleocr>=3.7.0"],
        "rapid": ["rapid-doc[cpu]"],
        "all": ["paddlepaddle==3.2.2", "paddleocr>=3.7.0", "rapid-doc[cpu]"],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: Apache Software License",
        "Topic :: Scientific/Engineering :: Image Recognition",
    ],
)
