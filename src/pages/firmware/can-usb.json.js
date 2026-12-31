// https://docs.canimal.io/firmware/can-usb.json: the release list `canimal update` reads.
import manifest from '../../data/firmware/can-usb.json';

export const GET = () => Response.json(manifest);
