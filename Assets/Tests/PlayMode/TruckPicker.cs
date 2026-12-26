using System.Collections.Generic;
using System.Linq;
using NightHaul;
using UnityEngine;
using UnityEngine.InputSystem;

/// Keys 1 to 5 choose which truck to drive in DriveTest, or the tractor, and put it back at its start, with the trailer it pulls. For trying out trucks; it is not in the game.
public class TruckPicker : MonoBehaviour
{
    public TruckControls[] Trucks;
    public ChaseCamera View;

    Pose[] starts;
    Dictionary<Trailer, Pose> trailerStarts;
    Truck current;
    string recoverHelp;

    void Start()
    {
        starts = System.Array.ConvertAll(Trucks, t => new Pose(t.transform.position, t.transform.rotation));
        trailerStarts = FindObjectsByType<Trailer>().ToDictionary(t => t, t => new Pose(t.transform.position, t.transform.rotation));
        recoverHelp = FindAnyObjectByType<Road>() ? "   hold R back on the road" : "";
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
        var trailer = current.Trailer;
        if (trailer)
        {
            trailer.DropLegs();
            trailer.Body.Place(trailerStarts[trailer]);
        }
        current.Body.Place(starts[index]);
        View.Target = current.transform;
    }

    string HitchHelp => current.Trailer ? current.Trailer.Busy ? "Wait..." : current.IsStanding ? "H unhitch" : ""
        : current.TrailerInReach ? "H HITCH" : current.Hitch ? "Back up to a trailer" : "";

    string RampHelp => current.RampsInReach is not { } trailer ? "" : !trailer.RampsFree ? "The ramps are blocked" : trailer.RampsDown ? "G close the ramps" : "G open the ramps";

    void OnGUI() => GUI.Label(new Rect(12, 8, 900, 24),
        $"1-{Trucks.Length} choose vehicle   WASD drive   Space handbrake   V view{recoverHelp}   {current.name}   {Mathf.Abs(current.Speed) * 3.6f:0} km/h   gear {current.Gear}   {HitchHelp}   {RampHelp}");
}
