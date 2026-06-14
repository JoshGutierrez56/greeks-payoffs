from setuptools import setup, find_packages
setup(
 name="greeks-payoffs",
 version="0.1.0",
 packages=find_packages(),
 install_requires=["numpy", "pandas", "matplotlib", "scipy"],
 python_requires=">=3.10",
)
