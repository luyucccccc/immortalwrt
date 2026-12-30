#!/usr/bin/env ucode

'use strict';

import { stdin, stdout } from 'fs';

import dispatch from 'luci.dispatcher';
import request from 'luci.http';

const OP_TOKEN = '__OP_TOKEN__';
const input_bufsize = 4096;

function main() {
	let input_available = +getenv('CONTENT_LENGTH') || 0;

	function read(len) {
		if (input_available == 0) {
			stdin.close();
			return null;
		}
		let chunk = stdin.read(min(input_available, len ?? input_bufsize, input_bufsize));
		if (chunk == null) {
			input_available = 0;
			stdin.close();
		}
		else {
			input_available -= length(chunk);
		}
		return chunk;
	}

	let req = request(getenv(), read, (data) => stdout.write(data));
	dispatch(req);
	req.close();
}

const uri = getenv('REQUEST_URI') || '';
const cookie = getenv('HTTP_COOKIE') || '';

if (substr(uri, 0, 13) == '/cgi-bin/luci') {
	// Never expose the default LuCI path; only the /op entry chain is allowed.
	stdout.write('Status: 403 Forbidden\r\nContent-Type: text/plain; charset=utf-8\r\nCache-Control: no-store\r\n\r\n403 Forbidden\r\n');
}
else if (substr(uri, 0, 3) == '/op' || substr(uri, 0, 11) == '/cgi-bin/op') {
	stdout.write('Set-Cookie: op_entry=' + OP_TOKEN + '; Path=/; HttpOnly; SameSite=Lax\r\n');
	main();
}
else if (index(cookie, 'op_entry=' + OP_TOKEN) >= 0) {
	main();
}
else {
	stdout.write('Status: 403 Forbidden\r\nContent-Type: text/plain; charset=utf-8\r\nCache-Control: no-store\r\n\r\n403 Forbidden\r\n');
}
