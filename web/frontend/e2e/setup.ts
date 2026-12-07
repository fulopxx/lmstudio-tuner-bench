// Global setup of the end-to-end tests: a fresh working folder before the first test.
import { prepare } from "./work";

export default function setup(): void {
  prepare();
}
