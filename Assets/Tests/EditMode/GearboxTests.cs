using NightHaul.Truck;
using NUnit.Framework;

public class GearboxTests
{
    static Gearbox NewBox() => new Gearbox(new[] { 7f, 5f, 3.6f }, 7f, 5f);

    [Test]
    public void BrakeWhileStoppedSelectsReverse_ThrottleSelectsFirst()
    {
        var box = NewBox();
        box.Update(0f, 0f, 1f, 600f);
        Assert.IsTrue(box.InReverse);
        Assert.AreEqual((1f, 0f), box.Pedals(0f, 1f), "brake pedal drives backwards in reverse");

        box.Update(0f, 1f, 0f, 600f);
        Assert.AreEqual(1, box.Gear);
    }

    [Test]
    public void BrakeWhileMovingDoesNotSelectReverse()
    {
        var box = NewBox();
        box.Update(5f, 0f, 1f, 1200f);
        Assert.AreEqual(1, box.Gear);
    }

    [Test]
    public void ShiftsUpAtHighRpmAndDownAtLowRpm_WithinRange()
    {
        var box = NewBox();
        box.Update(10f, 1f, 0f, 2000f);
        Assert.AreEqual(2, box.Gear);
        box.Update(10f, 1f, 0f, 2000f);
        box.Update(10f, 1f, 0f, 2000f);
        Assert.AreEqual(3, box.Gear, "never past top gear");

        box.Update(3f, 0f, 0f, 900f);
        Assert.AreEqual(2, box.Gear);
    }

    [Test]
    public void WaitsBetweenShifts()
    {
        var box = NewBox();
        box.Update(10f, 1f, 0f, 2000f, 0.02f);
        box.Update(10f, 1f, 0f, 900f, 0.02f);
        box.Update(10f, 1f, 0f, 2000f, 0.02f);
        Assert.AreEqual(2, box.Gear, "one shift, then hold for shiftDelay");
        for (int i = 0; i < 50; i++) box.Update(10f, 1f, 0f, 2000f, 0.02f);
        Assert.AreEqual(3, box.Gear, "shifts again after the delay");
    }
}
