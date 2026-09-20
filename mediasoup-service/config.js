const os = require('os');

const config = {
  listenIp: '0.0.0.0',
  listenPort: parseInt(process.env.PORT || '4000', 10),

  webRtcTransportOptions: {
    listenInfos: [
      {
        ip: process.env.MEDIASOUP_LISTEN_IP || '0.0.0.0',
        announcedIp: process.env.MEDIASOUP_ANNOUNCED_IP || getLocalIp(),
        portRange: {
          min: parseInt(process.env.RTC_MIN_PORT || '10000', 10),
          max: parseInt(process.env.RTC_MAX_PORT || '10100', 10),
        },
      },
    ],
    enableUdp: true,
    enableTcp: true,
    preferUdp: true,
    iceServers: getIceServers(),
  },

  plainTransportOptions: {
    listenIp: {
      ip: process.env.MEDIASOUP_LISTEN_IP || '0.0.0.0',
      announcedIp: process.env.MEDIASOUP_PLAIN_ANNOUNCED_IP || '172.20.0.29',
    },
    portRange: {
      min: parseInt(process.env.RTC_MIN_PORT || '10000', 10),
      max: parseInt(process.env.RTC_MAX_PORT || '10100', 10),
    },
    rtp: true,
    rtcp: true,
  },

  routerOptions: {
    mediaCodecs: [
      {
        kind: 'video',
        mimeType: 'video/VP8',
        clockRate: 90000,
        parameters: {
          'x-google-start-bitrate': 500,
        },
      },
      {
        kind: 'video',
        mimeType: 'video/VP9',
        clockRate: 90000,
        parameters: {
          'profile-id': 2,
          'x-google-start-bitrate': 500,
        },
      },
      {
        kind: 'video',
        mimeType: 'video/H264',
        clockRate: 90000,
        parameters: {
          'packetization-mode': 1,
          'profile-level-id': '42e01f',
          'level-asymmetry-allowed': 1,
          'x-google-start-bitrate': 500,
        },
      },
      {
        kind: 'audio',
        mimeType: 'audio/opus',
        clockRate: 48000,
        channels: 2,
      },
    ],
  },
};

function getLocalIp() {
  const interfaces = os.networkInterfaces();
  for (const name of Object.keys(interfaces)) {
    for (const iface of interfaces[name]) {
      if (iface.family === 'IPv4' && !iface.internal) {
        return iface.address;
      }
    }
  }
  return '127.0.0.1';
}

function getIceServers() {
  const servers = [];

  const stunUrl = process.env.STUN_URL;
  if (stunUrl) {
    servers.push({ urls: stunUrl });
  }

  const turnUrl = process.env.TURN_URL;
  if (turnUrl) {
    servers.push({
      urls: turnUrl,
      username: process.env.TURN_USERNAME || 'consultant',
      credential: process.env.TURN_CREDENTIAL || 'consultant123',
    });
  }

  if (servers.length === 0) {
    servers.push({ urls: 'stun:stun.l.google.com:19302' });
  }

  return servers;
}

module.exports = config;
