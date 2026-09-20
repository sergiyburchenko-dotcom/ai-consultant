const { v4: uuidv4 } = require('uuid');
const mediasoup = require('mediasoup');
const config = require('../config');

class Room {
  constructor(roomId, worker) {
    this.id = roomId;
    this.worker = worker;
    this.router = null;
    this.peers = new Map();
    this.broadcasters = new Map();
    this.createdAt = Date.now();
  }

  async init() {
    this.router = await this.worker.createRouter(config.routerOptions);
    console.log(`[Room:${this.id}] Router created`);
    return this;
  }

  getRouterRtpCapabilities() {
    return this.router.rtpCapabilities;
  }

  // --- Broadcaster management (avatar-service / FFmpeg) ---

  async createBroadcaster(broadcasterId, displayName) {
    const broadcaster = {
      id: broadcasterId,
      displayName: displayName || 'FFmpeg Broadcaster',
      transports: new Map(),
      producers: new Map(),
    };
    this.broadcasters.set(broadcasterId, broadcaster);
    console.log(`[Room:${this.id}] Broadcaster created: ${broadcasterId}`);
    return broadcaster;
  }

  async createBroadcasterTransport(broadcasterId, options = {}) {
    const broadcaster = this.broadcasters.get(broadcasterId);
    if (!broadcaster) throw new Error(`Broadcaster ${broadcasterId} not found`);

    const transport = await this.router.createPlainTransport({
      ...config.plainTransportOptions,
      comedia: true,
      rtcpMux: false,
    });

    const transportInfo = {
      id: transport.id,
      ip: transport.tuple.localIp,
      port: transport.tuple.localPort,
      rtcpPort: transport.rtcpTuple ? transport.rtcpTuple.localPort : undefined,
    };

    broadcaster.transports.set(transport.id, { transport, info: transportInfo });

    console.log(`[Room:${this.id}] Broadcaster transport created: ${transport.id} -> ${transportInfo.ip}:${transportInfo.port}`);

    return transportInfo;
  }

  async createBroadcasterProducer(broadcasterId, transportId, kind, rtpParameters) {
    const broadcaster = this.broadcasters.get(broadcasterId);
    if (!broadcaster) throw new Error(`Broadcaster ${broadcasterId} not found`);

    const { transport } = broadcaster.transports.get(transportId) || {};
    if (!transport) throw new Error(`Transport ${transportId} not found`);

    const producer = await transport.produce({ kind, rtpParameters });
    broadcaster.producers.set(producer.id, producer);

    console.log(`[Room:${this.id}] Broadcaster producer created: ${producer.id} (${kind})`);

    // Notify all peers with rtpCapabilities set
    for (const peer of this.peers.values()) {
      if (peer.rtpCapabilities && peer.ws && peer.ws.readyState === 1) {
        peer.ws.send(JSON.stringify({
          type: 'newProducer',
          producerId: producer.id,
          kind: producer.kind,
        }));
        console.log(`[Room:${this.id}] Notified peer ${peer.id} of new producer ${producer.id}`);
      }
    }

    return producer.id;
  }

  // --- Peer management (browser) ---

  async createPeer(peerId, ws) {
    const peer = {
      id: peerId,
      ws: ws,
      recvTransport: null,
      rtpCapabilities: null,
      consumers: new Map(),
    };
    this.peers.set(peerId, peer);
    console.log(`[Room:${this.id}] Peer created: ${peerId}`);
    return peer;
  }

  setPeerRtpCapabilities(peerId, rtpCapabilities) {
    const peer = this.peers.get(peerId);
    if (!peer) return;
    peer.rtpCapabilities = rtpCapabilities;
    console.log(`[Room:${this.id}] Peer rtpCapabilities set: ${peerId}`);
  }

  async notifyExistingProducers(peerId) {
    const peer = this.peers.get(peerId);
    if (!peer || !peer.ws || !peer.rtpCapabilities) return;

    for (const broadcaster of this.broadcasters.values()) {
      for (const [producerId, producer] of broadcaster.producers) {
        if (peer.ws.readyState === 1) {
          peer.ws.send(JSON.stringify({
            type: 'newProducer',
            producerId: producer.id,
            kind: producer.kind,
          }));
          console.log(`[Room:${this.id}] Notified peer ${peerId} of existing producer ${producerId}`);
        }
      }
    }
  }

  async createPeerRecvTransport(peerId) {
    const peer = this.peers.get(peerId);
    if (!peer) throw new Error(`Peer ${peerId} not found`);

    const transport = await this.router.createWebRtcTransport(config.webRtcTransportOptions);

    peer.recvTransport = transport;

    const transportInfo = {
      id: transport.id,
      iceParameters: transport.iceParameters,
      iceCandidates: transport.iceCandidates,
      dtlsParameters: transport.dtlsParameters,
    };

    console.log(`[Room:${this.id}] Peer recv transport created: ${peerId} -> ${transport.id}`);

    return transportInfo;
  }

  async connectPeerTransport(peerId, transportId, dtlsParameters) {
    const peer = this.peers.get(peerId);
    if (!peer) throw new Error(`Peer ${peerId} not found`);

    const transport = peer.recvTransport;
    if (!transport || transport.id !== transportId) throw new Error(`Transport ${transportId} not found`);

    await transport.connect({ dtlsParameters });
    console.log(`[Room:${this.id}] Peer transport connected: ${peerId}`);
  }

  async consumeForPeer(peerId, producerId) {
    const peer = this.peers.get(peerId);
    if (!peer) throw new Error(`Peer ${peerId} not found`);

    const producer = this.findProducer(producerId);
    if (!producer) throw new Error(`Producer ${producerId} not found`);

    return await this.createConsumer(peer, producer);
  }

  async createConsumer(peer, producer) {
    if (!peer.recvTransport) return null;

    // Check router can consume
    const canConsume = this.router.canConsume({
      producerId: producer.id,
      rtpCapabilities: peer.rtpCapabilities,
    });

    if (!canConsume) {
      console.log(`[Room:${this.id}] Cannot consume producer ${producer.id} for peer ${peer.id}`);
      return null;
    }

    const consumer = await peer.recvTransport.consume({
      producerId: producer.id,
      rtpCapabilities: peer.rtpCapabilities,
      paused: true,
    });

    peer.consumers.set(consumer.id, consumer);

    const consumerInfo = {
      id: consumer.id,
      producerId: producer.id,
      kind: consumer.kind,
      rtpParameters: consumer.rtpParameters,
    };

    console.log(`[Room:${this.id}] Consumer created: ${consumer.id} for peer ${peer.id}`);

    return consumerInfo;
  }

  findProducer(producerId) {
    for (const broadcaster of this.broadcasters.values()) {
      const producer = broadcaster.producers.get(producerId);
      if (producer) return producer;
    }
    return null;
  }

  async resumeConsumer(consumerId, peerId) {
    const peer = this.peers.get(peerId);
    if (!peer) return;

    const consumer = peer.consumers.get(consumerId);
    if (!consumer) return;

    await consumer.resume();
    console.log(`[Room:${this.id}] Consumer resumed: ${consumerId}`);
  }

  removePeer(peerId) {
    const peer = this.peers.get(peerId);
    if (!peer) return;

    // Close all consumers
    for (const consumer of peer.consumers.values()) {
      consumer.close();
    }

    // Close recv transport
    if (peer.recvTransport) {
      peer.recvTransport.close();
    }

    this.peers.delete(peerId);
    console.log(`[Room:${this.id}] Peer removed: ${peerId}`);
  }

  removeBroadcaster(broadcasterId) {
    const broadcaster = this.broadcasters.get(broadcasterId);
    if (!broadcaster) return;

    // Close all producers
    for (const producer of broadcaster.producers.values()) {
      producer.close();
    }

    // Close all transports
    for (const { transport } of broadcaster.transports.values()) {
      transport.close();
    }

    this.broadcasters.delete(broadcasterId);
    console.log(`[Room:${this.id}] Broadcaster removed: ${broadcasterId}`);
  }

  close() {
    for (const peerId of this.peers.keys()) {
      this.removePeer(peerId);
    }

    for (const broadcasterId of this.broadcasters.keys()) {
      this.removeBroadcaster(broadcasterId);
    }

    if (this.router) {
      this.router.close();
    }

    console.log(`[Room:${this.id}] Room closed`);
  }
}

module.exports = Room;
