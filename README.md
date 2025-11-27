Bot de Música para Discord

Este proyecto es un bot de Discord capaz de reproducir audio desde YouTube, administrar una cola de reproducción y manejar comandos básicos de control. Utiliza discord.py, yt-dlp y FFmpeg para el procesamiento y transmisión de audio.

Requisitos

Antes de ejecutar el bot, asegúrate de tener instalado:

-Python 3.10 o superior

-FFmpeg

-Discord Bot Token

Módulos necesarios:

-pip install discord.py yt-dlp

Configuración

Crea un bot en el portal de desarrolladores de Discord.

Copia tu token.

Asegúrate también de que FFmpeg esté instalado y disponible en tu sistema:

ffmpeg -version

Ejecución

En la carpeta del proyecto, ejecuta:

python bot.py

El bot iniciará sesión y estará listo para usar los comandos.

Comandos Disponibles

Comando	Descripción

$join	Conecta el bot al canal de voz del usuario.

$play <link o búsqueda>	Reproduce audio desde YouTube o agrega canciones a la cola.

$pause	Pausa la reproducción actual.

$resume	Reanuda la reproducción pausada.

$skip	Salta a la siguiente canción en la cola.

$stop	Detiene la reproducción y limpia la cola.

$queue	Muestra la cola actual.

$nowplaying / $np	Muestra la canción en reproducción.

$leave	Desconecta el bot y limpia datos del servidor.


No compartas tu token de bot públicamente.
