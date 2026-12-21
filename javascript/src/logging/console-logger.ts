import { inspect } from 'util';

import { KestraFunction, Log, Logger } from '../types';

export default class ConsoleLogger implements Logger {
  constructor(private readonly Kestra: KestraFunction) {}

  // console.trace prefixes "Trace: " and appends a stack, so Kestra would not match the line.
  trace(...message: any): void {
    console.debug(this._line('TRACE', message));
  }

  debug(...message: any): void {
    console.debug(this._line('DEBUG', message));
  }

  info(...message: any): void {
    console.info(this._line('INFO', message));
  }

  warn(...message: any): void {
    console.warn(this._line('WARN', message));
  }

  error(...message: any): void {
    console.error(this._line('ERROR', message));
  }

  _log(level: string, message: string | string[]): { logs: Log[] } {
    return {
      logs: (Array.isArray(message) ? message : [message]).map((value: string) => {
        return {
          level: level,
          message: value,
        };
      }),
    };
  }

  // Values JSON cannot hold (BigInt, a value that contains itself, a throwing toJSON) are logged as inspected text.
  _line(level: string, message: any[]): string {
    try {
      // Numbers, booleans and null still pass through as before, as _log always did.
      return this.Kestra.format(this._log(level, message.map(toMessage) as string[]));
    } catch {
      return this.Kestra.format(this._log(level, message.map(toText)));
    }
  }
}

// Kestra reads each log message as a string: a message that is an object or an array, or no message at all,
// makes it drop the line. Such values (an Error, an object, an array, undefined) are sent as the text console.log
// prints. Strings, numbers, booleans, null and values whose JSON is one of those (a Date) keep their current line.
function toMessage(value: unknown): unknown {
  if (typeof value === 'string') {
    return value;
  }
  let json: string | undefined;
  try {
    json = JSON.stringify(value);
  } catch {
    return value; // _line logs the whole call as inspected text
  }
  return json === undefined || json.startsWith('{') || json.startsWith('[') ? toText(value) : value;
}

function toText(value: unknown): string {
  if (typeof value === 'string') {
    return value;
  }
  try {
    return inspect(value);
  } catch {
    return '[value that cannot be printed]';
  }
}
