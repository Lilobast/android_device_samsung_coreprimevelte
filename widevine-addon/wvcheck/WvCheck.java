import android.media.MediaDrm;
import java.lang.ref.WeakReference;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.ByteBuffer;
import java.util.UUID;

/**
 * Reports what MediaDrm says about Widevine, from adb (no app install):
 *   adb push wvcheck.jar /data/local/tmp/
 *   adb shell CLASSPATH=/data/local/tmp/wvcheck.jar app_process /system/bin WvCheck
 * app_process has no application package name, which the MediaDrm constructor needs, so the
 * object is set up through its native_setup with the shell's package name.
 */
public class WvCheck {
    public static void main(String[] args) throws Exception {
        UUID wv = new UUID(0xEDEF8BA979D64ACEL, 0xA3C827DCD51D21EDL);
        boolean ok = MediaDrm.isCryptoSchemeSupported(wv);
        System.out.println("Widevine supported: " + ok);
        if (!ok) return;
        System.out.println("max security level: " + MediaDrm.getMaxSecurityLevel());

        Field f = Class.forName("sun.misc.Unsafe").getDeclaredField("theUnsafe");
        f.setAccessible(true);
        Object unsafe = f.get(null);
        MediaDrm d = (MediaDrm) unsafe.getClass().getMethod("allocateInstance", Class.class)
                .invoke(unsafe, MediaDrm.class);
        byte[] uuid = ByteBuffer.allocate(16).putLong(wv.getMostSignificantBits())
                .putLong(wv.getLeastSignificantBits()).array();
        Method setup = MediaDrm.class.getDeclaredMethod("native_setup", Object.class, byte[].class, String.class);
        setup.setAccessible(true);
        setup.invoke(d, new WeakReference<MediaDrm>(d), uuid, "com.android.shell");

        for (String p : new String[] {"vendor", "version", "description", "algorithms", "securityLevel", "systemId"}) {
            try {
                System.out.println(p + ": " + d.getPropertyString(p));
            } catch (Exception e) {
                System.out.println(p + ": <" + e.getClass().getSimpleName() + ">");
            }
        }
        try {
            byte[] s = d.openSession();
            System.out.println("session: opened (device is provisioned)");
            d.closeSession(s);
        } catch (android.media.NotProvisionedException e) {
            System.out.println("session: not provisioned yet (normal before first use online)");
        } catch (Exception e) {
            System.out.println("session: " + e);
        }
    }
}
