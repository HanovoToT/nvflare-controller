from setuptools import find_packages, setup

setup(
    name="nvflare-controller",
    version="2.0.0",
    packages=find_packages(),
    include_package_data=True,
    python_requires=">=3.10",
    install_requires=[
        "fastapi>=0.100",
        "uvicorn[standard]>=0.23",
        "pydantic>=2.0",
        "python-multipart>=0.0.6",
        "requests>=2.25",
    ],
    entry_points={
        "console_scripts": [
            "nvflare-controller=nvflare_controller.app:main",
        ],
    },
    author="HanovoToT",
    description="NVFlare Controller - Independent control panel for NVFlare Dashboard, POC, Server, and Client management",
    long_description=open("README.md").read() if __name__ == "__main__" else "",
    long_description_content_type="text/markdown",
    url="https://github.com/HanovoToT/nvflare-controller",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)
