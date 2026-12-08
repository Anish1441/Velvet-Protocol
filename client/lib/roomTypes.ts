export type RoomId =
  | "gates" | "library" | "conservatory" | "atrium_vault"
  | "corridor" | "cellar" | "foyer" | "skylight";

export interface RoomObject {
  id: string;
  label: string;
  // position and size as % of the stage
  x: number; y: number; width: number; height: number;
  clueId: string;
  clueText: string;
  unlocksPromptId: string;
}

export interface Room {
  id: RoomId;
  name: string;
  round: number;
  background?: string; // image path later; gradient used if missing
  objects: RoomObject[];
}