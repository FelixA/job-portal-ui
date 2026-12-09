const CHARSET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';

const generateRandomValue = (length = 12) =>
	Array.from(
		crypto.getRandomValues(new Uint32Array(length)),
		(number) => CHARSET[number % CHARSET.length],
	).join('');

export const password = generateRandomValue();
