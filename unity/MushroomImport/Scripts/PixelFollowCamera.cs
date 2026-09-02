using UnityEngine;

/// <summary>
/// Камера їде за мандрівником і стає рівно на піксель.
///
/// Без округлення камера зупиняється між пікселями, і весь світ починає
/// дрібно тремтіти: тайли то злипаються, то розходяться на піксель. У грі
/// це робить followCam(), тут те саме.
/// </summary>
[ExecuteAlways]
public class PixelFollowCamera : MonoBehaviour
{
    public Transform target;
    public int pixelsPerUnit = 16;

    void LateUpdate()
    {
        if (target == null) return;
        float p = pixelsPerUnit;
        var t = target.position;
        transform.position = new Vector3(
            Mathf.Round(t.x * p) / p,
            Mathf.Round(t.y * p) / p,
            transform.position.z);
    }
}
