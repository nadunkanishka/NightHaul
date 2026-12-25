using NightHaul;
using UnityEngine;
using UnityEngine.InputSystem;

/// Keys 1 to 4 choose which truck to drive in DriveTest, and put it back at its start. For trying out trucks; it is not in the game.
public class TruckPicker : MonoBehaviour
{
    public TruckControls[] Trucks;
    public ChaseCamera View;

    Pose[] starts;
    Truck current;

    void Start()
    {
        starts = System.Array.ConvertAll(Trucks, t => new Pose(t.transform.position, t.transform.rotation));
        Pick(0);
    }

    void Update()
    {
        for (var i = 0; i < Trucks.Length; i++)
            if (Keyboard.current != null && Keyboard.current[Key.Digit1 + i].wasPressedThisFrame) Pick(i);
    }

    public void Pick(int index)
    {
        for (var i = 0; i < Trucks.Length; i++) Trucks[i].enabled = i == index;
        current = Trucks[index].GetComponent<Truck>();
        current.Body.linearVelocity = current.Body.angularVelocity = Vector3.zero;
        current.Body.position = starts[index].position;
        current.Body.rotation = starts[index].rotation;
        View.Target = current.transform;
    }

    void OnGUI() => GUI.Label(new Rect(12, 8, 900, 24),
        $"1-4 choose truck   WASD drive   Space handbrake   {current.name}   {Mathf.Abs(current.Speed) * 3.6f:0} km/h   gear {current.Gear}");
}
