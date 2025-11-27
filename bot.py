import discord
from discord.ext import commands
import yt_dlp
import asyncio
from collections import deque
from functools import partial
import os
from dotenv import load_dotenv

load_dotenv()

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

bot = commands.Bot(command_prefix='$', intents=intents)
queues = {}

ydl_opts = {
    'format': 'bestaudio/best',
    'noplaylist': False,
    'quiet': True,
    'no_warnings': True,
    'default_search': 'ytsearch',
    'extract_flat': 'in_playlist',
}

ffmpeg_options = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': '-vn'
}

class MusicPlayer:
    def __init__(self, ctx):
        self.ctx = ctx
        self.queue = deque()
        self.current = None
        self.voice_client = None

    async def add_to_queue(self, url):
        loop = asyncio.get_event_loop()
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                extract = partial(ydl.extract_info, url, download=False)
                info = await loop.run_in_executor(None, extract)

                if info is None:
                    return 0

                if 'entries' in info:
                    count = 0
                    for entry in info['entries']:
                        if entry:
                            self.queue.append({
                                'url': entry.get('url') or f"https://www.youtube.com/watch?v={entry['id']}",
                                'title': entry.get('title', 'Desconocido'),
                                'duration': int(entry.get('duration', 0) or 0),
                                'webpage_url': entry.get('webpage_url', '')
                            })
                            count += 1
                    return count
                else:
                    self.queue.append({
                        'url': info.get('url') or info.get('webpage_url'),
                        'title': info.get('title', 'Desconocido'),
                        'duration': int(info.get('duration', 0) or 0),
                        'webpage_url': info.get('webpage_url', '')
                    })
                    return 1
        except:
            return 0

    async def get_stream_url(self, song):
        loop = asyncio.get_event_loop()
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                extract = partial(ydl.extract_info, song['webpage_url'] or song['url'], download=False)
                info = await loop.run_in_executor(None, extract)
                return info['url']
        except:
            return None

    async def play_next(self):
        if len(self.queue) == 0:
            self.current = None
            await self.ctx.send("Cola terminada")
            return

        self.current = self.queue.popleft()
        stream_url = await self.get_stream_url(self.current)

        if stream_url is None:
            await self.ctx.send("Error al obtener el audio. Saltando.")
            await self.play_next()
            return

        source = discord.FFmpegPCMAudio(stream_url, **ffmpeg_options)

        def after(err):
            coro = self.play_next()
            fut = asyncio.run_coroutine_threadsafe(coro, bot.loop)
            try:
                fut.result()
            except:
                pass

        self.voice_client.play(source, after=after)
        dur = int(self.current['duration'])
        await self.ctx.send(f"Reproduciendo: {self.current['title']} ({dur//60}:{dur%60:02d})")

@bot.event
async def on_ready():
    print(f'{bot.user} listo. Prefijo: $')

@bot.command()
async def join(ctx):
    if not ctx.author.voice:
        await ctx.send("Debes estar en un canal de voz.")
        return
    channel = ctx.author.voice.channel
    if ctx.voice_client:
        await ctx.voice_client.move_to(channel)
    else:
        await channel.connect()
    await ctx.send(f"Conectado a {channel.name}")

@bot.command()
async def play(ctx, *, url):
    if not ctx.voice_client:
        if ctx.author.voice:
            await ctx.author.voice.channel.connect()
        else:
            await ctx.send("Debes estar en un canal de voz.")
            return

    guild_id = ctx.guild.id
    if guild_id not in queues:
        queues[guild_id] = MusicPlayer(ctx)
        queues[guild_id].voice_client = ctx.voice_client

    player = queues[guild_id]
    msg = await ctx.send("Procesando...")

    count = await player.add_to_queue(url)

    if count == 0:
        await msg.edit(content="No se pudo procesar el link.")
        return

    await msg.edit(content=f"{count} canción(es) agregada(s).")

    if not ctx.voice_client.is_playing() and player.current is None:
        await player.play_next()

@bot.command()
async def pause(ctx):
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.pause()
        await ctx.send("Pausado")
    else:
        await ctx.send("No hay reproducción activa")

@bot.command()
async def resume(ctx):
    if ctx.voice_client and ctx.voice_client.is_paused():
        ctx.voice_client.resume()
        await ctx.send("Reanudado")
    else:
        await ctx.send("No está pausado")

@bot.command()
async def skip(ctx):
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.stop()
        await ctx.send("Saltado")
    else:
        await ctx.send("No hay reproducción activa")

@bot.command()
async def stop(ctx):
    guild_id = ctx.guild.id
    if guild_id in queues:
        queues[guild_id].queue.clear()
        queues[guild_id].current = None
    if ctx.voice_client:
        ctx.voice_client.stop()
        await ctx.send("Detenido y cola limpiada")
    else:
        await ctx.send("No estoy conectado")

@bot.command()
async def queue(ctx):
    guild_id = ctx.guild.id
    if guild_id not in queues or len(queues[guild_id].queue) == 0:
        await ctx.send("Cola vacía")
        return

    player = queues[guild_id]
    text = ""

    if player.current:
        dur = int(player.current['duration'])
        text += f"Reproduciendo: {player.current['title']} ({dur//60}:{dur%60:02d})\n\n"

    for i, song in enumerate(list(player.queue)[:10], 1):
        dur = int(song['duration'])
        text += f"{i}. {song['title']} ({dur//60}:{dur%60:02d})\n"

    await ctx.send(text)

@bot.command()
async def nowplaying(ctx):
    guild_id = ctx.guild.id
    if guild_id in queues and queues[guild_id].current:
        c = queues[guild_id].current
        dur = int(c['duration'])
        await ctx.send(f"Reproduciendo: {c['title']} ({dur//60}:{dur%60:02d})")
    else:
        await ctx.send("No hay nada reproduciéndose")

@bot.command()
async def leave(ctx):
    if ctx.voice_client:
        guild_id = ctx.guild.id
        if guild_id in queues:
            queues[guild_id].queue.clear()
            del queues[guild_id]
        await ctx.voice_client.disconnect()
        await ctx.send("Desconectado")
    else:
        await ctx.send("No estoy en ningún canal")

bot.run(os.getenv('TOKEN'))


