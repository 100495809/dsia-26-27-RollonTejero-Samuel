# Declaración de Uso de Inteligencia Artificial

Este documento describe el uso de herramientas de Inteligencia Artificial como apoyo durante el desarrollo del Proyecto III y como parte de la función de generación del informe de tasación.

### Explicaciones de código y diagnóstico de errores

Se han utilizado Google (Gemini; Hydrogen) y GitHub Copilot en VS Code para comprender errores, analizar posibles cambios y revisar el código y la documentación. Las propuestas se contrastaron con el repositorio y se revisaron antes de incorporarlas.

### Diseño y revisión de pruebas

ChatGPT y Gemini también se utilizaron como apoyo para plantear pruebas y analizar sus resultados. Las pruebas automatizadas simulan las llamadas a los servicios de IA y geocodificación, por lo que no envían datos de tasaciones a esos proveedores.

### Generación del informe de tasación

La aplicación utiliza NVIDIA NIM con el modelo `nvidia/nemotron-3.5-super-vl-120b-a12b`, mediante el SDK de Python `openai`, para generar el texto explicativo de la tasación a partir de los datos del inmueble y del precio calculado por Scikit-Learn. El modelo genera el informe, pero no calcula el precio. Esta función también se puede ejecutar en modo mock.

### Generación de código y documentación

Se han utilizado Gemini y GitHub Copilot como apoyo para proponer y revisar cambios de código y mejorar la documentación. La IA se ha utilizado como herramienta de asistencia, no como sustituto de la revisión del equipo.
