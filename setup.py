from setuptools import setup, find_packages

setup(
    name='code-optimizer',
    version='0.1.0',
    description='智能代码优化助手系统',
    author='Code Optimizer Team',
    packages=find_packages(),
    install_requires=[
        'astroid>=2.15.0',
        'pycodestyle>=2.10.0',
        'pylint>=2.17.0',
        'numpy>=1.24.0',
        'scikit-learn>=1.2.0',
        'jinja2>=3.1.0',
        'click>=8.1.0',
        'colorama>=0.4.6',
        'tqdm>=4.65.0',
    ],
    entry_points={
        'console_scripts': [
            'code-optimizer=code_optimizer.cli:main',
        ],
    },
    python_requires='>=3.8',
)
