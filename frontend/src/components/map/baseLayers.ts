export type BaseLayerKey =
  | "standard"
  | "satellite"
  | "dark"
  | "mapbox-satellite"
  | "mapbox-streets";

export interface BaseLayer {
  key: BaseLayerKey;
  label: string;
  url: string;
  attribution: string;
}

const MAPBOX_TOKEN: string | undefined = import.meta.env.VITE_MAPBOX_TOKEN;

const mapboxLayers: BaseLayer[] = MAPBOX_TOKEN
  ? [
      {
        key: "mapbox-satellite",
        label: "Mapbox Satellite",
        url: `https://api.mapbox.com/styles/v1/mapbox/satellite-v9/tiles/256/{z}/{x}/{y}?access_token=${MAPBOX_TOKEN}`,
        attribution: "© Mapbox © OpenStreetMap",
      },
      {
        key: "mapbox-streets",
        label: "Mapbox Streets",
        url: `https://api.mapbox.com/styles/v1/mapbox/streets-v12/tiles/256/{z}/{x}/{y}?access_token=${MAPBOX_TOKEN}`,
        attribution: "© Mapbox © OpenStreetMap",
      },
    ]
  : [];

export const BASE_LAYERS: BaseLayer[] = [
  {
    key: "standard",
    label: "Standard",
    url: "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: "&copy; OpenStreetMap contributors",
  },
  {
    key: "satellite",
    label: "Satellite",
    url:
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attribution: "Tiles &copy; Esri — Source: Esri, Maxar, Earthstar Geographics",
  },
  {
    key: "dark",
    label: "Dark",
    url: "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
    attribution: "&copy; OpenStreetMap contributors &copy; CARTO",
  },
  ...mapboxLayers,
];

export function getBaseLayer(key: BaseLayerKey): BaseLayer {
  return BASE_LAYERS.find((l) => l.key === key) ?? BASE_LAYERS[0];
}