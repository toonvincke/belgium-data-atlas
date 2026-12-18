/**
 * Single entry point for all data access. UI code imports from "@/data" only,
 * so swapping demo modules for real processed files never touches components.
 */
export * from "./types";
export * from "./demo";
export * from "./municipalities";
export * from "./boundaries";
export * from "./census";
export * from "./indicators";
export * from "./rail";
export * from "./elections";
export * from "./layers";
export * from "./insights";
export * from "./datasets";

export * from "./infrabel";
export * from "./transit";
