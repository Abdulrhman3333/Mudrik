import fixture from '../../../../contracts/example_spec.json';
import Prototype from '../../components/Prototype';
import type {AppSpec} from '../../lib/contracts';
export default function Preview(){return <main><Prototype spec={fixture as AppSpec}/></main>}
