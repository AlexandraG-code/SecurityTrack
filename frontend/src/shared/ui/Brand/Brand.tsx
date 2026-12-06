import { SafetyCertificateOutlined } from '@ant-design/icons';
import styles from './Brand.module.scss'

/** Название и декоративный знак SecurityTrack для страницы входа и шапки рабочего пространства. */
export function Brand() {
  return (
    <div className={styles.brand}>
      <span className={styles.brandIcon} aria-hidden="true"><SafetyCertificateOutlined /></span>
      <span>SecurityTrack</span>
    </div>
  );
}
