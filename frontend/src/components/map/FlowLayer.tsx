import { useEffect } from "react";
import { useMap } from "react-leaflet";
import L from "leaflet";

// Modelled North Indian Ocean monsoon circulation for the MVP.
// No live wind/current feed is available, so this overlay renders a
// representative circulation (SW monsoon drift + Bay of Bengal swirl) to
// convey wind speed and surface drift. It is clearly labelled as modelled.
const FIELD_MIN_LAT = 3;
const FIELD_MAX_LAT = 27;
const FIELD_MIN_LNG = 62;
const FIELD_MAX_LNG = 100;

const LNG_SPAN = FIELD_MAX_LNG - FIELD_MIN_LNG;
const LAT_SPAN = FIELD_MAX_LAT - FIELD_MIN_LAT;

interface FlowSample {
  u: number;
  v: number;
  speed: number;
}

function sampleField(x: number, y: number, phase: number): FlowSample {
  let u = 0.38 + Math.sin(x * Math.PI * 2 + phase) * 0.16;
  let v = 0.28 + Math.sin(y * Math.PI * 2 + phase * 1.3) * 0.16;

  const dx = x - 0.58;
  const dy = y - 0.34;
  const r2 = dx * dx + dy * dy;
  const swirl = Math.exp(-r2 / 0.055) * 0.9;
  u += -dy * swirl;
  v += dx * swirl;

  const coast = Math.max(0, 1 - (y - 0.82) / 0.18);
  u *= 1 - 0.45 * coast;
  v *= 1 - 0.45 * coast;

  const speed = Math.sqrt(u * u + v * v) || 1;
  return { u, v, speed };
}

interface Particle {
  lat: number;
  lng: number;
  seed: number;
}

function rand(min: number, max: number): number {
  return min + Math.random() * (max - min);
}

function makeParticles(count: number): Particle[] {
  const list: Particle[] = [];
  for (let i = 0; i < count; i++) {
    list.push({
      lat: rand(FIELD_MIN_LAT, FIELD_MAX_LAT),
      lng: rand(FIELD_MIN_LNG, FIELD_MAX_LNG),
      seed: Math.random() * Math.PI * 2,
    });
  }
  return list;
}

function windColor(speed: number): string {
  const s = Math.min(speed, 1.3);
  return `hsla(${48 - s * 26}, 95%, 60%, ${0.4 + s * 0.45})`;
}

function currentColor(speed: number): string {
  const s = Math.min(speed, 1.3);
  return `hsla(${196 - s * 12}, 92%, 66%, ${0.42 + s * 0.4})`;
}

class FlowParticleLayer extends L.Layer {
  private canvas?: HTMLCanvasElement;
  private ctx?: CanvasRenderingContext2D;
  private windParticles: Particle[] = [];
  private currentParticles: Particle[] = [];
  private raf = 0;
  private running = false;
  private phase = 0;

  onAdd(map: L.Map): this {
    const pane = map.getPane("overlayPane");
    if (!pane) {
      return this;
    }
    const canvas = L.DomUtil.create("canvas", "leaflet-flow-canvas") as HTMLCanvasElement;
    canvas.style.position = "absolute";
    canvas.style.left = "0";
    canvas.style.top = "0";
    canvas.style.pointerEvents = "none";
    canvas.style.zIndex = "400";
    pane.appendChild(canvas);
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d") ?? undefined;
    this.windParticles = this.seedParticles(360, map);
    this.currentParticles = this.seedParticles(260, map);
    this.resize();
    map.on("resize", this.resize, this);
    this.running = true;
    this.raf = requestAnimationFrame(this.frame);
    return this;
  }

  onRemove(map: L.Map): this {
    this.running = false;
    cancelAnimationFrame(this.raf);
    map.off("resize", this.resize, this);
    if (this.canvas && this.canvas.parentNode) {
      this.canvas.parentNode.removeChild(this.canvas);
    }
    this.canvas = undefined;
    this.ctx = undefined;
    return this;
  }

  /** Seed particles inside the current viewport so the overlay is always dense. */
  private seedParticles(count: number, map: L.Map): Particle[] {
    const bounds = this.spawnBounds(map);
    const list: Particle[] = [];
    for (let i = 0; i < count; i++) {
      list.push({
        lat: rand(bounds.south, bounds.north),
        lng: rand(bounds.west, bounds.east),
        seed: Math.random() * Math.PI * 2,
      });
    }
    return list;
  }

  private spawnBounds(map: L.Map): { south: number; north: number; west: number; east: number } {
    const b = map.getBounds();
    const west = Math.max(FIELD_MIN_LNG, b.getWest());
    const east = Math.min(FIELD_MAX_LNG, b.getEast());
    const south = Math.max(FIELD_MIN_LAT, b.getSouth());
    const north = Math.min(FIELD_MAX_LAT, b.getNorth());
    if (east <= west || north <= south) {
      // Viewport is essentially outside the modelled field; fall back to the field.
      return { south: FIELD_MIN_LAT, north: FIELD_MAX_LAT, west: FIELD_MIN_LNG, east: FIELD_MAX_LNG };
    }
    return { south, north, west, east };
  }

  private resize = (): void => {
    const map = this.mapOwner();
    const context = this.ctx;
    if (!map || !this.canvas || !context) {
      return;
    }
    const size = map.getSize();
    const dpr = window.devicePixelRatio || 1;
    this.canvas.width = Math.round(size.x * dpr);
    this.canvas.height = Math.round(size.y * dpr);
    this.canvas.style.width = `${size.x}px`;
    this.canvas.style.height = `${size.y}px`;
    context.setTransform(dpr, 0, 0, dpr, 0, 0);
  };

  private mapOwner(): L.Map | undefined {
    if (this._map) {
      return this._map as L.Map;
    }
    return undefined;
  }

  private frame = (): void => {
    if (!this.running) {
      return;
    }
    this.draw();
    this.raf = requestAnimationFrame(this.frame);
  };

  private draw(): void {
    const map = this.mapOwner();
    const ctx = this.ctx;
    if (!map || !ctx || map.getSize().x === 0) {
      return;
    }
    const size = map.getSize();
    ctx.clearRect(0, 0, size.x, size.y);
    ctx.lineCap = "round";
    this.phase += 0.014;
    const bounds = this.spawnBounds(map);
    // wind particles move faster and are drawn slightly thinner than currents
    this.drawSystem(ctx, map, bounds, this.windParticles, this.phase, 3.4, 1.5, windColor);
    this.drawSystem(ctx, map, bounds, this.currentParticles, this.phase + 0.9, 1.9, 1.25, currentColor);
  }

  private drawSystem(
    ctx: CanvasRenderingContext2D,
    map: L.Map,
    bounds: { south: number; north: number; west: number; east: number },
    particles: Particle[],
    phase: number,
    pixelSpeed: number,
    lineWidth: number,
    colorFor: (speed: number) => string
  ): void {
    ctx.lineWidth = lineWidth;
    for (const p of particles) {
      const x = (p.lng - FIELD_MIN_LNG) / LNG_SPAN;
      const y = (p.lat - FIELD_MIN_LAT) / LAT_SPAN;

      // Respawn (mix: leave the field, or randomly to keep density in view).
      if (x < -0.02 || x > 1.02 || y < -0.02 || y > 1.02 || Math.random() < 0.02) {
        p.lat = rand(bounds.south, bounds.north);
        p.lng = rand(bounds.west, bounds.east);
        continue;
      }

      const s = sampleField(x, y, phase + p.seed);
      const speed = Math.min(s.speed, 1.4);
      const len = pixelSpeed * speed;
      const ux = s.u / s.speed;
      const vy = s.v / s.speed;

      const from = map.latLngToContainerPoint([p.lat, p.lng]);
      const headX = from.x + ux * len;
      const headY = from.y + -vy * len;
      const head = map.containerPointToLatLng([headX, headY]);
      p.lat = head.lat;
      p.lng = head.lng;

      // Comet-like streak: brighter head, fading tail behind the head.
      const tailX = from.x - ux * len * 4;
      const tailY = from.y - -vy * len * 4;
      const color = colorFor(speed);

      ctx.strokeStyle = color;
      ctx.beginPath();
      ctx.moveTo(tailX, tailY);
      ctx.lineTo(headX, headY);
      ctx.stroke();

      // Arrowhead at the head to make the flow direction unambiguous.
      const ang = Math.atan2(headY - tailY, headX - tailX);
      const ah = 5 * (0.7 + 0.3 * (speed / 2));
      ctx.beginPath();
      ctx.moveTo(headX, headY);
      ctx.lineTo(headX - ah * Math.cos(ang - 0.5), headY - ah * Math.sin(ang - 0.5));
      ctx.moveTo(headX, headY);
      ctx.lineTo(headX - ah * Math.cos(ang + 0.5), headY - ah * Math.sin(ang + 0.5));
      ctx.stroke();
    }
  }
}

interface FlowOverlayProps {
  enabled: boolean;
}

export function FlowOverlay({ enabled }: FlowOverlayProps): JSX.Element | null {
  const map = useMap();
  useEffect(() => {
    if (!enabled) {
      return undefined;
    }
    const layer = new FlowParticleLayer();
    layer.addTo(map);
    return () => {
      layer.remove();
    };
  }, [enabled, map]);
  return null;
}