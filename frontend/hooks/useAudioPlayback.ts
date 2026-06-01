"use client";

import { useCallback, useEffect, useRef, useState } from "react";

interface UseAudioPlaybackOptions {
  onEnd?: () => void;
  onStart?: () => void;
  onError?: (error: Error) => void;
}

export function useAudioPlayback(options: UseAudioPlaybackOptions = {}) {
  const { onEnd, onStart, onError } = options;
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentSrc, setCurrentSrc] = useState<string | null>(null);
  const [duration, setDuration] = useState(0);
  const [currentTime, setCurrentTime] = useState(0);

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const urlRef = useRef<string | null>(null);

  // Initialize audio element once
  useEffect(() => {
    const audio = new Audio();
    audio.preload = "auto";
    audioRef.current = audio;

    const onLoadedMetadata = () => setDuration(audio.duration || 0);
    const onTimeUpdate = () => setCurrentTime(audio.currentTime);
    const onPlayHandler = () => {
      setIsPlaying(true);
      onStart?.();
    };
    const onPauseHandler = () => setIsPlaying(false);
    const onEndedHandler = () => {
      setIsPlaying(false);
      setCurrentTime(0);
      onEnd?.();
    };
    const onErrorHandler = () => {
      setIsPlaying(false);
      onError?.(new Error("Audio playback error"));
    };

    audio.addEventListener("loadedmetadata", onLoadedMetadata);
    audio.addEventListener("timeupdate", onTimeUpdate);
    audio.addEventListener("play", onPlayHandler);
    audio.addEventListener("pause", onPauseHandler);
    audio.addEventListener("ended", onEndedHandler);
    audio.addEventListener("error", onErrorHandler);

    return () => {
      audio.removeEventListener("loadedmetadata", onLoadedMetadata);
      audio.removeEventListener("timeupdate", onTimeUpdate);
      audio.removeEventListener("play", onPlayHandler);
      audio.removeEventListener("pause", onPauseHandler);
      audio.removeEventListener("ended", onEndedHandler);
      audio.removeEventListener("error", onErrorHandler);
      audio.pause();
      if (urlRef.current) URL.revokeObjectURL(urlRef.current);
    };
  }, [onEnd, onStart, onError]);

  const play = useCallback(async (source: string | Blob) => {
    if (!audioRef.current) return;

    // Cleanup previous
    if (urlRef.current) {
      URL.revokeObjectURL(urlRef.current);
      urlRef.current = null;
    }

    let url: string;
    if (typeof source === "string") {
      url = source;
    } else {
      url = URL.createObjectURL(source);
      urlRef.current = url;
    }

    audioRef.current.src = url;
    setCurrentSrc(url);

    try {
      await audioRef.current.play();
    } catch (e) {
      const err = e as Error;
      onError?.(err);
    }
  }, [onError]);

  const pause = useCallback(() => {
    audioRef.current?.pause();
  }, []);

  const stop = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }
    setIsPlaying(false);
  }, []);

  const setVolume = useCallback((volume: number) => {
    if (audioRef.current) {
      audioRef.current.volume = Math.max(0, Math.min(1, volume));
    }
  }, []);

  return {
    isPlaying,
    currentSrc,
    duration,
    currentTime,
    play,
    pause,
    stop,
    setVolume,
  };
}
