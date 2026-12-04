import { LocalSource } from './local'
import { DataSource } from '../types'
import { DemoSource } from './demo'
import { FirebaseSource } from './firebase'
export { DemoSource, FirebaseSource }
export const createSource = (mode: 'demo' | 'hardware'): DataSource => (mode === 'demo' ? new DemoSource() : new LocalSource())
