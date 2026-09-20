const express = require('express');
const http = require('http');
const { WebSocketServer } = require('ws');
const cors = require('cors');
const config = require('./config');
const Room = require('./lib/Room');

const app = express();
app.use(cors());
app.use(express.json());

const server = http.createServer(app);
const wss = new WebSocketServer({ server, path: '/ws' });

// mediasoup Worker
let worker = null;
const rooms = new Map();

async function createWorker() {
  const mediasoup = require('mediasoup');
  worker = await mediasoup.createWorker({
    rtcMinPort: parseInt(process.env.RTC_MIN_PORT || '10000', 10),
    rtcMaxPort: parseInt(process.env.RTC_MAX_PORT || '10100', 10),
  });

  worker.on('died', () => {
    console.error('[Worker] mediasoup Worker died, exiting...');
    process.exit(1);
  });

  console.log(`[Worker] mediasoup Worker created (PID: ${worker.pid})`);
  return worker;
}

async function getOrCreateRoom(roomId) {
  if (rooms.has(roomId)) {
    return rooms.get(roomId);
  }

  const room = await new Room(roomId, worker).init();
  rooms.set(roomId, room);

  // Auto-cleanup after 1 hour of inactivity
  room.lastActivity = Date.now();

  return room;
}

// --- HTTP API ---

// Health check
app.get('/health', (req, res) => {
  res.json({
    status: 'ok',
    rooms: rooms.size,
    workerPid: worker ? worker.pid : null,
  });
});

// Get room info
app.get('/rooms/:roomId', async (req, res) => {
  try {
    const room = await getOrCreateRoom(req.params.roomId);
    res.json({
      roomId: room.id,
      peers: room.peers.size,
      broadcasters: room.broadcasters.size,
      routerRtpCapabilities: room.getRouterRtpCapabilities(),
    });
  } catch (error) {
    console.error('[API] Get room error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Create broadcaster (avatar-service)
app.post('/rooms/:roomId/broadcasters', async (req, res) => {
  try {
    const room = await getOrCreateRoom(req.params.roomId);
    const { peerId, displayName, device } = req.body;
    const broadcasterId = peerId || `broadcaster-${Date.now()}`;

    await room.createBroadcaster(broadcasterId, displayName || 'FFmpeg');
    res.json({ peerId: broadcasterId });
  } catch (error) {
    console.error('[API] Create broadcaster error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Create broadcaster transport (PlainTransport for RTP)
app.post('/rooms/:roomId/broadcasters/:broadcasterId/transports', async (req, res) => {
  try {
    const room = await getOrCreateRoom(req.params.roomId);
    const { direction } = req.body;

    const transportInfo = await room.createBroadcasterTransport(req.params.broadcasterId);
    res.json(transportInfo);
  } catch (error) {
    console.error('[API] Create broadcaster transport error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Create broadcaster producer
app.post('/rooms/:roomId/broadcasters/:broadcasterId/producers', async (req, res) => {
  try {
    const room = await getOrCreateRoom(req.params.roomId);
    const { transportId, kind, rtpParameters, appData } = req.body;

    const producerId = await room.createBroadcasterProducer(
      req.params.broadcasterId,
      transportId,
      kind,
      rtpParameters
    );
    res.json({ producerId });
  } catch (error) {
    console.error('[API] Create broadcaster producer error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Join broadcaster to room
app.post('/rooms/:roomId/broadcasters/:broadcasterId/join', async (req, res) => {
  // No-op for now, broadcaster is auto-joined on creation
  res.json({ status: 'ok' });
});

// Delete broadcaster
app.delete('/rooms/:roomId/broadcasters/:broadcasterId', async (req, res) => {
  try {
    const room = rooms.get(req.params.roomId);
    if (room) {
      room.removeBroadcaster(req.params.broadcasterId);
    }
    res.json({ status: 'ok' });
  } catch (error) {
    console.error('[API] Delete broadcaster error:', error);
    res.status(500).json({ error: error.message });
  }
});

// --- WebSocket signaling for browser peers ---

wss.on('connection', (ws, req) => {
  let peerId = null;
  let roomId = null;

  console.log('[WS] New connection');

  ws.on('message', async (data) => {
    try {
      const message = JSON.parse(data.toString());

      switch (message.type) {
        case 'join': {
          roomId = message.roomId || 'default';
          peerId = message.peerId || `peer-${Date.now()}`;

          const room = await getOrCreateRoom(roomId);
          const peer = await room.createPeer(peerId, ws);
          peer.rtpCapabilities = message.rtpCapabilities;

          ws.send(JSON.stringify({
            type: 'joined',
            peerId,
            roomId,
            routerRtpCapabilities: room.getRouterRtpCapabilities(),
          }));

          console.log(`[WS] Peer joined: ${peerId} -> room ${roomId}`);
          break;
        }

        case 'createRecvTransport': {
          const room = rooms.get(roomId);
          if (!room) throw new Error('Room not found');

          const transportInfo = await room.createPeerRecvTransport(peerId);
          ws.send(JSON.stringify({
            type: 'recvTransportCreated',
            ...transportInfo,
          }));
          break;
        }

        case 'connectTransport': {
          const room = rooms.get(roomId);
          if (!room) throw new Error('Room not found');

          await room.connectPeerTransport(peerId, message.transportId, message.dtlsParameters);
          ws.send(JSON.stringify({
            type: 'transportConnected',
            transportId: message.transportId,
          }));
          break;
        }

        case 'consume': {
          const room = rooms.get(roomId);
          if (!room) throw new Error('Room not found');

          const consumerInfo = await room.consumeForPeer(peerId, message.producerId);
          if (consumerInfo) {
            ws.send(JSON.stringify({
              type: 'consumed',
              ...consumerInfo,
            }));
          }
          break;
        }

        case 'updateRtpCapabilities': {
          const room = rooms.get(roomId);
          if (!room) throw new Error('Room not found');

          room.setPeerRtpCapabilities(peerId, message.rtpCapabilities);
          await room.notifyExistingProducers(peerId);
          console.log(`[WS] Peer rtpCapabilities updated: ${peerId}`);
          break;
        }

        case 'resume': {
          const room = rooms.get(roomId);
          if (!room) throw new Error('Room not found');

          await room.resumeConsumer(message.consumerId, peerId);
          ws.send(JSON.stringify({
            type: 'resumed',
            consumerId: message.consumerId,
          }));
          break;
        }

        default:
          console.log(`[WS] Unknown message type: ${message.type}`);
      }
    } catch (error) {
      console.error('[WS] Message error:', error);
      ws.send(JSON.stringify({
        type: 'error',
        error: error.message,
      }));
    }
  });

  ws.on('close', () => {
    if (peerId && roomId) {
      const room = rooms.get(roomId);
      if (room) {
        room.removePeer(peerId);

        // Close room if empty
        if (room.peers.size === 0 && room.broadcasters.size === 0) {
          room.close();
          rooms.delete(roomId);
          console.log(`[WS] Room closed: ${roomId}`);
        }
      }
    }
    console.log(`[WS] Connection closed: ${peerId}`);
  });

  ws.on('error', (error) => {
    console.error('[WS] Error:', error);
  });
});

// --- Room cleanup interval ---

setInterval(() => {
  const now = Date.now();
  for (const [roomId, room] of rooms.entries()) {
    if (room.peers.size === 0 && room.broadcasters.size === 0) {
      if (now - room.createdAt > 3600000) { // 1 hour
        room.close();
        rooms.delete(roomId);
        console.log(`[Cleanup] Room removed: ${roomId}`);
      }
    }
  }
}, 60000); // Check every minute

// --- Start server ---

async function start() {
  await createWorker();

  server.listen(config.listenPort, config.listenIp, () => {
    console.log(`[Server] mediasoup-service listening on ${config.listenIp}:${config.listenPort}`);
    console.log(`[Server] WebSocket at ws://${config.listenIp}:${config.listenPort}/ws`);
  });
}

start().catch((error) => {
  console.error('[Server] Failed to start:', error);
  process.exit(1);
});

// Graceful shutdown
process.on('SIGTERM', () => {
  console.log('[Server] SIGTERM received, shutting down...');
  for (const room of rooms.values()) {
    room.close();
  }
  if (worker) {
    worker.close();
  }
  server.close();
  process.exit(0);
});
